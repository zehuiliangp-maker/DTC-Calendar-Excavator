"""Wayback discovery CLI. Keep observations separate from campaign decisions."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time as midnight, timedelta, timezone
from email.utils import parsedate_to_datetime
import gzip
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import re
import sys
import threading
import time
import zlib
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from lxml import etree, html

VERSION = "0.3.0"
UTC = timezone.utc
FMT = "%Y%m%d%H%M%S"
FIELDS = "timestamp,original,statuscode,mimetype,digest,length"
CDX = "https://web.archive.org/cdx/search/cdx?"
REPLAY = "https://web.archive.org/web/"
AVAILABLE = "https://archive.org/wayback/available?"
MAX_BODY = 32 * 1024 * 1024
ONE_DAY = timedelta(days=1)


def utc(stamp):
    return datetime.strptime(stamp, FMT).replace(tzinfo=UTC)


def build_query_window(start, end, zone, padding=7):
    if start > end:
        raise ValueError("start must not follow end")
    def boundary(day):
        return datetime.combine(day, midnight.min, zone).astimezone(UTC)
    return (boundary(start - padding * ONE_DAY).strftime(FMT),
            (boundary(end + (padding + 1) * ONE_DAY) - timedelta(seconds=1)).strftime(FMT))


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(content)
    tmp.replace(path)


def write_json(path, data):
    if path.suffix == ".jsonl":
        text = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in data)
    else:
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    save(path, text.encode())


class Failure(Exception):
    def __init__(self, reason, detail, status=None):
        super().__init__(str(detail))
        self.reason, self.status = reason, status


class ArchiveRedirect(HTTPRedirectHandler):
    """Never follow a replay redirect out to the live web."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(("https://web.archive.org/", "https://archive.org/")):
            raise Failure("live_content", newurl, code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def retry_after(value):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 0


def unpack(body):
    if body.startswith(b"\x1f\x8b"):
        from io import BytesIO
        with gzip.GzipFile(fileobj=BytesIO(body)) as f:
            body = f.read(MAX_BODY + 1)
    if len(body) > MAX_BODY:
        raise ValueError("response too large")
    return body


class Archive:
    def __init__(self, root, offline=False, retries=3, timeout=30):
        self.root, self.offline = Path(root), offline
        self.retries, self.timeout = retries, timeout
        self.lock = threading.Lock()
        self.resume_at = 0.0
        self.stats = Counter()

    def has_index(self, url, match, window):
        query = CDX + urlencode(cdx_params(url, window, match), safe=",")
        key = hashlib.sha256(query.encode()).hexdigest()
        return (self.root / "indexes" / (key + ".json")).exists()

    def get(self, url, kind="index"):
        key = hashlib.sha256(url.encode()).hexdigest()
        path = self.root / ("raw" if kind == "replay" else "indexes") / key
        meta = path.with_suffix(".json")
        data = path.with_suffix(".html" if kind == "replay" else ".bin")
        if meta.exists() and data.exists():
            with self.lock:
                self.stats["cache_hits"] += 1
            return json.loads(meta.read_bytes()), data.read_bytes()
        if self.offline:
            raise Failure("cache_miss", url)
        for attempt in range(self.retries + 1):
            delay = (2, 5, 10, 10)[min(3, attempt)]
            while True:
                with self.lock:
                    wait = self.resume_at - time.monotonic()
                    if wait <= 0:
                        self.resume_at = time.monotonic() + 0.35
                        self.stats["requests"] += 1
                        break
                time.sleep(wait)
            try:
                req = Request(url, headers={"User-Agent": "DTC-Calendar-Excavator/" + VERSION,
                                            "Accept-Encoding": "gzip"})
                with build_opener(ArchiveRedirect()).open(req, timeout=self.timeout) as response:
                    body = unpack(response.read(MAX_BODY + 1))
                    info = dict(request=url, final=response.url, http=response.status,
                                memento=response.headers.get("Memento-Datetime"),
                                content_type=response.headers.get_content_type(),
                                file=data.relative_to(self.root).as_posix())
                    if kind == "index":
                        parse_cdx(body)
                    elif kind == "availability":
                        json.loads(body)
                    if not body:
                        raise ValueError("empty response")
                save(data, body)
                write_json(meta, info)
                return info, body
            except HTTPError as exc:
                code = exc.code
                after = retry_after(exc.headers.get("Retry-After"))
                exc.close()
                if code in (401, 403, 451):
                    raise Failure("access_restricted", url, code)
                failure = Failure("rate_limited" if code == 429 else kind + "_error", exc, code)
                if code not in (408, 429, 500, 502, 503, 504):
                    raise failure
                delay = max(delay, after)
                if code == 429 or after:
                    with self.lock:
                        self.resume_at = max(self.resume_at, time.monotonic() + delay)
            except (OSError, HTTPException, ValueError, EOFError, zlib.error) as exc:
                failure = Failure(kind + "_error", exc)
            if attempt == self.retries:
                raise failure
            with self.lock:
                self.stats["retries"] += 1
            time.sleep(delay)


def parse_cdx(raw):
    table = json.loads(raw)
    if not isinstance(table, list):
        raise ValueError("expected CDX array")
    if not table:
        return [], None
    header, *rows = table
    if not isinstance(header, list) or not all(k in header for k in FIELDS.split(",")):
        raise ValueError("incomplete CDX header")
    key = None
    if rows and isinstance(rows[-1], list) and len(rows[-1]) == 1:
        key = rows.pop()[0]
        if not isinstance(key, str) or not key.strip():
            raise ValueError("bad CDX resume key")
        if rows and not rows[-1]:
            rows.pop()
    result = []
    for row in rows:
        if not isinstance(row, list) or len(row) != len(header):
            raise ValueError("truncated CDX row")
        entry = dict(zip(header, row))
        if any(not isinstance(entry[k], str) for k in FIELDS.split(",")):
            raise ValueError("invalid CDX field")
        if not re.fullmatch(r"\d{14}", entry["timestamp"]):
            raise ValueError("invalid timestamp")
        utc(entry["timestamp"])
        result.append(entry)
    return result, key


def cdx_params(url, window, match):
    return dict(url=re.sub(r"^https?://", "", url), matchType=match,
                **{"from": window[0], "to": window[1]}, fl=FIELDS,
                output="json", limit=1000, showResumeKey="true")


def fetch_cdx(archive, url, window, match="exact"):
    params = cdx_params(url, window, match)
    seen = set()
    while True:
        query = CDX + urlencode(params, safe=",")
        _, body = archive.get(query)
        rows, key = parse_cdx(body)
        yield from rows
        if not key:
            return
        if key in seen:
            raise Failure("index_error", "repeated resumeKey")
        params["resumeKey"] = key
        seen.add(key)


def replay_url(row):
    return REPLAY + row["timestamp"] + "/" + row["original"]


def is_html(row):
    return row["statuscode"] == "200" and row["mimetype"] in ("text/html", "application/xhtml+xml")


def select_snapshots(rows, zone, depth):
    """Keep every index row. Prioritize daily boundaries before intermediate versions."""
    days = defaultdict(list)
    for row in sorted(rows, key=lambda r: r["timestamp"]):
        if is_html(row):
            days[utc(row["timestamp"]).astimezone(zone).date()].append(row)
    result = [r for group in days.values() for r in (group[:1] + group[1:][-1:])]
    for group in days.values():
        for i, row in enumerate(group[1:-1], 1):
            digest = row["digest"]
            if depth == "deep" or digest in ("", "-") or digest != group[i-1]["digest"]:
                result.append(row)
    return result


WRAPPED = re.compile(r"^/web/(\d{14})(?:[a-z]{1,4}_)?/(https?://.+)$", re.I)
TRACK = {"gclid", "fbclid", "msclkid", "_pos", "_sid", "_ss", "mc_cid", "mc_eid"}
SIGNAL = re.compile(
    r"(?<![a-z])(?:sales?|deals?|promo(?:tions?)?|discounts?|offers?|coupons?|savings?|"
    r"giveaways?|rewards?|flash|clearance|subsid(?:y|ies)|pre[- ]?orders?|launch(?:es)?|"
    r"early[- ]?bird|new[- ]?releases?|madness|black[- ]?friday|cyber[- ]?monday|"
    r"new[- ]?year|holiday|christmas|livestream|trade[- ]?in|events?|sweepstakes|"
    r"free[- ]?gift|buy\s+\d|save\s+[$\d]|[\d,.]+%\s*off)(?![a-z])", re.I)
ERROR_PAGE = re.compile(
    r"^(?:access denied|forbidden|just a moment|attention required|404\b|page not found|"
    r"wayback machine|robot check|captcha|temporarily unavailable)", re.I)


def unwrap(url):
    part = urlsplit(url)
    m = WRAPPED.match(part.path)
    if m and part.hostname in (None, "web.archive.org"):
        return m[1], m[2] + ("?" + part.query if part.query else "")
    return None, url


def canonical(link, base, scopes):
    """Strip archive rewrites and analytics only, preserving variant and market keys."""
    try:
        _, link = unwrap(link.strip())
        p = urlsplit(urljoin(base, link))
        if p.scheme not in ("http", "https") or p.username or p.port not in (None, 80, 443):
            return None
        if not any(p.hostname == host and (p.path + "/").startswith(prefix)
                   for host, prefix in scopes):
            return None
        query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                 if k.lower() not in TRACK and not k.lower().startswith("utm_")
                 and not (k == "ref" and v in ("navi", "banner", "nav", "homepage", "footer", "bar"))]
        return urlunsplit(("https", p.hostname, p.path.rstrip("/") or "/", urlencode(query), ""))
    except ValueError:
        return None


def compact(value):
    return " ".join(value.split())


def read_page(body, base, scopes):
    try:
        root = html.fromstring(body, parser=html.HTMLParser(encoding="utf-8"))
    except (etree.ParserError, ValueError):
        raise Failure("partial_content", "HTML parse failed")
    title = compact(root.findtext(".//title") or "")
    for tag in root.xpath('//script|//style|//template|//noscript|//*[@id="wm-ipp-base" or @id="wm-ipp"]'):
        tag.drop_tree()
    content = root.find("body")
    if content is None:
        content = root
    text = compact(" ".join(content.itertext()))
    # The replay itself can be HTTP 200 while the archived response is a redirect.
    status = re.search(r"Got an HTTP (\d{3}) response at crawl time", text, re.I)
    if status:
        destinations = root.xpath(
            '//p[contains(concat(" ", normalize-space(@class), " "), " code ")'
            ' and contains(concat(" ", normalize-space(@class), " "), " target ")]/text()')
        if status[1].startswith("3") and destinations:
            dest = destinations[-1].strip()
            if dest and not re.search(r"[\s|]", dest):
                raise Failure("redirect", dest, int(status[1]))
        raise Failure("replay_error", status[0], int(status[1]))
    text = re.sub(r"^The Wayback Machine - https?://web\.archive\.org/web/\S+\s*", "", text)
    if ERROR_PAGE.search(title) or "Wayback Machine has not archived that URL" in text[:500]:
        raise Failure("access_restricted" if re.search("captcha|access denied|forbidden", title, re.I)
                      else "replay_error", title or text[:100])
    if not text and not content.xpath(".//img"):
        raise Failure("partial_content", "empty body")
    links = set()
    for a in root.xpath('//a[@href]|//area[@href]|//*[@data-href or @data-url]'):
        href = a.get("href") or a.get("data-href") or a.get("data-url")
        if not href or href.startswith("#"):
            continue
        link = canonical(href, base, scopes)
        if not link or link == base:
            continue
        label = compact(" ".join([a.get("title", ""), a.get("aria-label", ""),
                                  *a.itertext(), *a.xpath(".//img/@alt")]))[:240]
        links.add((link, label))
    fingerprint = hashlib.sha256((text + repr(sorted(links))).encode()).hexdigest()
    promo = sorted((u, label) for u, label in links if candidate(u, label))
    return dict(title=title, fingerprint=fingerprint, links=sorted(links),
                promo_fingerprint=hashlib.sha256(repr(promo).encode()).hexdigest(),
                status="partial_content" if len(text) < 30 else "valid")


def read_sitemap(body, base, scopes):
    try:
        root = etree.fromstring(body, parser=etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError as exc:
        raise Failure("partial_content", str(exc))
    tag = etree.QName(root).localname
    if tag not in ("sitemapindex", "urlset"):
        raise Failure("partial_content", "not a sitemap")
    links = {canonical(node.text, base, scopes) for node in root.findall("./*/{*}loc") if node.text}
    return dict(status="valid", sitemap=tag, links=[(u, "") for u in sorted(links - {None})])


def fetch_snapshot(archive, row, zone, scopes, sitemap=False):
    # The normal sitemap replay can be a 200 HTML toolbar shell instead of XML.
    url = (REPLAY + row["timestamp"] + "id_/" + row["original"]) if sitemap else replay_url(row)
    info, body = archive.get(url, "replay")
    stamp, original = unwrap(info["final"])
    if not stamp or not info["final"].startswith(REPLAY):
        raise Failure("live_content", info["final"])
    if info["memento"]:
        try:
            stamp = parsedate_to_datetime(info["memento"]).astimezone(UTC).strftime(FMT)
        except (TypeError, ValueError, OverflowError):
            raise Failure("timestamp_mismatch", info["memento"])
    base = canonical(original, original, scopes)
    if not base:
        raise Failure("market_mismatch", original)
    if not sitemap and info["content_type"] not in ("text/html", "application/xhtml+xml"):
        raise Failure("partial_content", info["content_type"])
    page = (read_sitemap if sitemap else read_page)(body, base, scopes)
    try:
        actual = utc(stamp)
    except ValueError:
        raise Failure("timestamp_mismatch", stamp)
    return dict(**info, **page, original=original, timestamp=stamp, base=base,
                captured_at_utc=actual.isoformat(), captured_at_local=actual.astimezone(zone).isoformat(),
                requested_timestamp=row["timestamp"], requested_url=row["original"],
                archive_url=REPLAY + stamp + "/" + original)


def candidate(url, label):
    path = urlsplit(url).path
    if re.match(r"^/(?:products?|account|cart|blogs?|policies|search|checkout)(?:/|$)", path):
        return False
    if path in ("", "/") or re.search(r"\.(?:xml|pdf|css|js|jpg|png|svg|zip|webp)$", path, re.I):
        return False
    return bool(SIGNAL.search(path.replace("_", "-") + " " + label))


class Discovery:
    def __init__(self, args, archive):
        self.args, self.archive = args, archive
        self.zone = ZoneInfo(args.timezone)
        self.window = build_query_window(args.start, args.end, self.zone)
        self.period = build_query_window(args.start, args.end, self.zone, 0)
        roots = [urlsplit(s) for s in [args.url, *args.allow]]
        if any(p.scheme not in ("https", "http") or not p.hostname or p.query or p.fragment
               or p.username or p.port for p in roots):
            raise ValueError("use a market URL including https:// and no query or port")
        self.scopes = [(p.hostname, p.path.rstrip("/") + "/") for p in roots]
        self.home = args.url.rstrip("/") + "/"
        self.rows, self.observations, self.gaps = {}, [], []
        self.pages = {}
        self.mentions = set()
        self.queries = []
        self.home_rows = []
        self.seen = set()

    def in_period(self, stamp):
        return self.period[0] <= stamp <= self.period[1]

    def gap(self, reason, url, **detail):
        self.gaps.append(dict(reason=reason, url=url, **detail))

    def index(self, url, match="exact", window=None, split=True):
        lo, hi = window or self.window
        query = dict(url=url, match=match, start=lo, end=hi)
        rows = {}
        try:
            for row in fetch_cdx(self.archive, url, (lo, hi), match):
                if not lo <= row["timestamp"] <= hi:
                    continue
                link = canonical(row["original"], url, self.scopes)
                if not link or (match == "exact" and link != canonical(url, url, self.scopes)):
                    continue
                key = (row["original"], row["timestamp"])
                self.rows[key] = rows[key] = row
        except Failure as exc:
            query["complete"] = False
            mid = utc(lo) + (utc(hi) - utc(lo)) / 2
            sub = (lo, mid.strftime(FMT))
            tail = ((mid + timedelta(seconds=1)).strftime(FMT), hi)
            cached_split = (exc.reason == "cache_miss" and split and
                            any(self.archive.has_index(url, match, part) for part in (sub, tail)))
            if split and (exc.reason == "index_error" or cached_split) and utc(hi) - utc(lo) > ONE_DAY:
                before = len(self.queries)
                for pair in (sub, tail):
                    for row in self.index(url, match, pair, False):
                        rows[(row["original"], row["timestamp"])] = row
                query["complete"] = all(q["complete"] for q in self.queries[before:])
                query["split"] = True
            else:
                self.gap(exc.reason, url, stage="index", window=[lo, hi],
                         status=exc.status, detail=str(exc))
        else:
            query["complete"] = True
        if query["complete"] and not rows and not window:
            self.gap("no_capture", url, stage="index", window=[lo, hi], match=match)
        self.queries.append(dict(**query, rows=len(rows)))
        return list(rows.values())

    def record(self, link, label, source, stamp, ref):
        if source in ("homepage", "linked_page"):
            self.mentions.add((stamp, ref, link, label, source))
        if not candidate(link, label):
            return
        doc = self.pages.setdefault(link, {"url": link, "sources": {}, "labels": [],
                                           "in_period": False, "checked": False})
        doc["in_period"] |= self.in_period(stamp)
        if label and label not in doc["labels"] and len(doc["labels"]) < 12:
            doc["labels"].append(label)
        src = doc["sources"].setdefault(source, dict(first=stamp, last=stamp, example=ref))
        if stamp < src["first"]:
            src["example"] = ref
        src["first"] = min(stamp, src["first"])
        src["last"] = max(stamp, src["last"])
        if self.in_period(stamp):
            src.setdefault("period_example", ref)
            if label and "period_label" not in src:
                src["period_label"] = label
                src["label_source"] = ref

    def replay(self, rows, source):
        sitemap = source == "sitemap"
        chosen = ([r for r in rows if r["statuscode"] == "200"] if sitemap else
                  select_snapshots(rows, self.zone, self.args.depth))
        # A historical 3xx is a lead only. Accept only its actual, in-scope landing.
        chosen += [r for r in rows if r["statuscode"] in ("301", "302", "307", "308")]
        todo = []
        for r in chosen:
            if replay_url(r) not in self.seen:
                todo.append(r)
                self.seen.add(replay_url(r))

        def download(row):
            try:
                return fetch_snapshot(self.archive, row, self.zone, self.scopes, sitemap)
            except Failure as exc:
                return exc

        children = set()
        with ThreadPoolExecutor(max_workers=self.args.workers) as pool:
            for i, (row, page) in enumerate(zip(todo, pool.map(download, todo)), 1):
                if i % 25 == 0 or i == len(todo):
                    print(source, row["original"], f"{i}/{len(todo)}", file=sys.stderr, flush=True)
                target = replay_url(row)
                if isinstance(page, Failure):
                    if page.reason == "redirect":
                        destination = canonical(str(page), row["original"], self.scopes)
                        if destination:
                            self.record(destination, "", "redirect", row["timestamp"], target)
                        self.gap("redirect", target, archived_status=page.status, destination=str(page))
                    else:
                        self.gap(page.reason, target, stage="replay", status=page.status, detail=str(page))
                    continue
                stamp = page["timestamp"]
                if row["timestamp"] != stamp:
                    self.gap("timestamp_mismatch", target, actual=page["archive_url"])
                if not self.window[0] <= stamp <= self.window[1]:
                    continue
                if canonical(row["original"], row["original"], self.scopes) != page["base"]:
                    self.record(page["base"], page.get("title", ""), "redirect", stamp, page["archive_url"])
                    self.gap("redirect", target, actual=page["archive_url"])
                    continue
                if page["status"] != "valid":
                    self.gap(page["status"], target)
                page["source"] = source
                links = page.pop("links")
                self.observations.append(page)
                if page.get("sitemap") == "sitemapindex":
                    children.update(link for link, _ in links if not re.search(
                        r"sitemap_(?:products|blogs|images)", link, re.I))
                    continue
                for link, label in links:
                    self.record(link, label, source, stamp, page["archive_url"])
        return sorted(children)

    def nearby(self, url, stamp):
        api = AVAILABLE + urlencode(dict(url=url, timestamp=stamp))
        try:
            _, data = self.archive.get(api, "availability")
            closest = json.loads(data).get("archived_snapshots", {}).get("closest", {})
            actual, original = unwrap(closest.get("url", ""))
            if (closest.get("available") and str(closest.get("status")) == "200"
                    and actual == closest.get("timestamp") and actual
                    and self.window[0] <= actual <= self.window[1]
                    and canonical(original, url, self.scopes) == canonical(url, url, self.scopes)):
                return [dict(timestamp=actual, original=original, statuscode="200",
                             mimetype="text/html", digest="-", length="-")]
        except (AttributeError, ValueError, TypeError) as exc:
            self.gap("availability_error", api, stage="availability", detail=str(exc))
        except Failure as exc:
            self.gap(exc.reason, api, stage="availability", status=exc.status, detail=str(exc))
        return []

    def discover_pages(self):
        home = self.home_rows
        if not any(map(is_html, home)) and self.args.nearby:
            home = home + self.nearby(self.home, self.period[0])
        self.replay(home, "homepage")
        self.export()
        if not self.args.skip_sitemap:
            sitemap = urljoin(self.home, "sitemap.xml")
            for child in self.replay(self.index(sitemap), "sitemap"):
                self.replay(self.index(child), "sitemap")
        for prefix in self.args.prefix or ["pages/", "collections/"]:
            url = urljoin(self.home, prefix)
            if not canonical(url, self.home, self.scopes):
                raise ValueError("out-of-scope prefix")
            for row in self.index(url, "prefix"):
                if is_html(row):
                    link = canonical(row["original"], self.home, self.scopes)
                    self.record(link, "", "prefix", row["timestamp"], replay_url(row))
        self.export()
        # Only follow candidates discovered by this run. No brand-specific seeds.
        for doc in self.ranked()[:self.args.follow]:
            url = doc["url"]
            rows = self.index(url)
            doc["indexed_html"] = sum(map(is_html, rows))
            if not doc["indexed_html"] and self.args.nearby:
                rows += self.nearby(url, next(iter(doc["sources"].values()))["first"])
            doc["checked"] = True
            self.replay(rows, "linked_page")
            doc["valid_replays"] = len({p["archive_url"] for p in self.observations
                                        if p["base"] == url and p["status"] == "valid"})

    def ranked(self):
        def rank(page):
            home = page["sources"].get("homepage", {})
            return ("period_example" not in home, not page["in_period"],
                    not any(re.search(r"[%$]|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b",
                                      label, re.I) for label in page["labels"]), page["url"])
        return sorted(self.pages.values(), key=rank)

    def export(self):
        folder = self.archive.root
        home = [r for r in self.home_rows if self.in_period(r["timestamp"])]
        pages = self.ranked()
        replays = [p for p in self.observations if p["source"] == "homepage"
                   and self.in_period(p["timestamp"]) and p["status"] == "valid"]
        def local_days(rows):
            return {utc(r["timestamp"]).astimezone(self.zone).date() for r in rows}
        days = {self.args.start + i * ONE_DAY for i in range((self.args.end - self.args.start).days + 1)}
        indexed = local_days(r for r in home if is_html(r))
        index_only = self.args.command == "index"
        usable = (bool(indexed) if index_only else bool(replays or any(p["in_period"] for p in pages)))
        state = "partial" if self.gaps or indexed != days or (
            not index_only and local_days(replays) != days) else "complete"
        summary = dict(status=state if usable else "unavailable",
                       home_index_window=len(self.home_rows), home_index_period=len(home),
                       home_status_period=Counter(r["statuscode"] for r in home),
                       home_html_period=sum(map(is_html, home)),
                       home_index_days=len(indexed),
                       days_without_indexed_html=sorted(map(str, days - indexed)),
                       home_valid_captures=len({p["archive_url"] for p in replays}),
                       home_content_versions=len({p["fingerprint"] for p in replays}),
                       home_promo_link_versions=len({p["promo_fingerprint"] for p in replays}),
                       home_verified_days=len(local_days(replays)),
                       days_without_verified_home=sorted(map(str, days - local_days(replays))),
                       candidates_window=len(pages),
                       candidates_period=sum(p["in_period"] for p in pages),
                       homepage_candidates_period=sum("period_example" in p["sources"].get("homepage", {})
                                                      for p in pages),
                       checked_urls=sum(p["checked"] for p in pages),
                       urls_with_valid_replay=sum(p.get("valid_replays", 0) > 0 for p in pages),
                       gaps=Counter(g["reason"] for g in self.gaps))
        settings = {k: str(v) if isinstance(v, (Path, date)) else v for k, v in vars(self.args).items()}
        if index_only:
            summary = {k: v for k, v in summary.items() if k.startswith("home_index")
                       or k in ("status", "home_html_period", "home_status_period", "gaps",
                                "days_without_indexed_html")}
            folder = folder / "index"
        write_json(folder / "manifest.json", dict(version=VERSION, settings=settings,
                   window_utc=self.window, period_utc=self.period, queries=self.queries,
                   transport=self.archive.stats))
        write_json(folder / "snapshot-index.jsonl", [self.rows[k] for k in sorted(self.rows)])
        if not index_only:
            write_json(folder / "discovered-pages.json", pages)
            write_json(folder / "observations.jsonl", self.observations)
            fields = ("timestamp", "archive_url", "url", "label", "source")
            write_json(folder / "links.jsonl", (dict(zip(fields, m)) for m in sorted(self.mentions)))
        write_json(folder / "errors.jsonl", self.gaps)
        write_json(folder / "coverage.json", summary)
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["index", "discover"])
    parser.add_argument("--url", required=True)
    parser.add_argument("--from", dest="start", type=date.fromisoformat, required=True)
    parser.add_argument("--to", dest="end", type=date.fromisoformat, required=True)
    parser.add_argument("--timezone", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--depth", choices=["standard", "deep"], default="standard")
    parser.add_argument("--prefix", action="append", help="repeatable, defaults to pages/ and collections/")
    parser.add_argument("--allow", action="append", default=[], help="additional market root URL")
    parser.add_argument("--skip-sitemap", action="store_true")
    parser.add_argument("--nearby", action="store_true", help="try Availability for missing HTML")
    parser.add_argument("--follow", type=int, default=12, help="maximum candidate pages to inspect")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--workers", type=int, choices=[1, 2], default=2)
    parser.add_argument("--retries", type=int, choices=range(4), default=3)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    if args.timeout < 1 or args.follow < 0:
        parser.error("require timeout > 0 and follow >= 0")
    client = Archive(args.out, args.offline, args.retries, args.timeout)
    try:
        run = Discovery(args, client)
        run.home_rows = run.index(run.home)
        if args.command == "discover":
            run.discover_pages()
        summary = run.export()
    except (ValueError, ZoneInfoNotFoundError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2))
    if summary["status"] == "unavailable":
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
