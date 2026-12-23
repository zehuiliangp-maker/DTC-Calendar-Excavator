"""Offline checks for archive lookup and discovery, without a list of brand pages."""
from datetime import date
import gzip
import json
from pathlib import Path
import sys
import unittest
from email.message import Message
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/marketing-calendar/scripts"))
import wayback as wb

ZONE = ZoneInfo("America/Los_Angeles")
HOME = "https://shop.example/"
SCOPES = [("shop.example", "/"), ("www.example", "/us/")]
WINDOW = ("20251225080000", "20260208075959")
STAMP = "20260101080000"
HEADER = ["mimetype", "original", "digest", "length", "statuscode", "timestamp"]


def sample(stamp=STAMP, status="200", digest="A"):
    return ["text/html", HOME, digest, "512", status, stamp]


class IndexTests(unittest.TestCase):
    def test_calendar_window_including_dst(self):
        self.assertEqual(wb.build_query_window(date(2026, 1, 1), date(2026, 1, 31), ZONE), WINDOW)
        day = date(2026, 3, 8)
        self.assertEqual(wb.build_query_window(day, day, ZONE, 0),
                         ("20260308080000", "20260309065959"))

    def test_pagination_and_archived_429(self):
        client = Mock()
        pages = [[HEADER, sample(), [], ["a+b &"]], [HEADER, sample("20260102080000", "429")]]
        client.get.side_effect = [({}, json.dumps(p).encode()) for p in pages]
        rows = list(wb.fetch_cdx(client, HOME, WINDOW, "prefix"))
        query = parse_qs(urlsplit(client.get.call_args.args[0]).query)
        self.assertEqual(query["resumeKey"], ["a+b &"])
        self.assertEqual(query["matchType"], ["prefix"])
        self.assertEqual([r["statuscode"] for r in rows], ["200", "429"])
        self.assertEqual(wb.select_snapshots(rows, ZONE, "deep"), rows[:1])

    def test_repeated_key_aborts(self):
        client = Mock()
        client.get.return_value = {}, json.dumps([HEADER, sample(), [], ["same"]]).encode()
        with self.assertRaises(wb.Failure) as error:
            list(wb.fetch_cdx(client, HOME, WINDOW))
        self.assertEqual(error.exception.reason, "index_error")
        self.assertEqual(client.get.call_count, 2)

    def test_truncated_rows_are_not_empty_indexes(self):
        self.assertEqual(wb.parse_cdx(b"[]"), ([], None))
        with self.assertRaises(ValueError):
            wb.parse_cdx(json.dumps([HEADER, sample()[:-1]]).encode())

    def test_local_day_boundaries_and_intraday_changes(self):
        # The first four observations belong to Jan 1 in California.
        stamps = [STAMP, "20260101090000", "20260101100000", "20260102075959", "20260102080000"]
        rows = [dict(zip(HEADER, sample(s, digest=d))) for s, d in zip(stamps, "AABBB")]
        for depth, expected in [("standard", [0, 2, 3, 4]), ("deep", range(5))]:
            selected = wb.select_snapshots(rows, ZONE, depth)
            self.assertCountEqual([r["timestamp"] for r in selected], [stamps[i] for i in expected])


class ReplayTests(unittest.TestCase):
    def test_scoped_links_and_analytics(self):
        href = wb.REPLAY + STAMP + "id_/" + HOME + "offer/?utm_source=ad&variant=7&ref=navi#buy"
        self.assertEqual(wb.canonical(href, HOME, SCOPES), HOME + "offer?variant=7")
        self.assertEqual(wb.canonical("/web/" + STAMP + "/" + HOME + "offer", HOME, SCOPES),
                         HOME + "offer")
        for external in ("//www.example/usa/sale", "//shop.example.fake/", "javascript:go()"):
            self.assertIsNone(wb.canonical(external, HOME, SCOPES))

    def test_announcement_bar_is_tracking_but_custom_ref_is_preserved(self):
        self.assertEqual(wb.canonical("/sale?ref=bar", HOME, SCOPES), HOME + "sale")
        self.assertEqual(wb.canonical("/sale?ref=vip", HOME, SCOPES), HOME + "sale?ref=vip")

    def test_compression_and_link_sources(self):
        body = (b'<html><body><script>"/fake"</script><div id="wm-ipp"><a href="/menu">bad</a>'
                b'</div><a href="/kit"><img alt="Buy 3 Get 1 Free"></a></body></html>')
        self.assertEqual(wb.unpack(gzip.compress(body)), body)
        self.assertEqual(wb.unpack(body), body)
        self.assertEqual(wb.read_page(body, HOME, SCOPES)["links"], [(HOME + "kit", "Buy 3 Get 1 Free")])

    def test_archived_redirect_can_be_wrapped_in_200_html(self):
        body = (b'<html><body><p class="target">https://shop.example/sale | 22:54:59 January 16, 2026</p>'
                b'<p>Got an HTTP 301 response at crawl time</p>'
                b'<p class="code shift target">/deal</p></body></html>')
        with self.assertRaises(wb.Failure) as error:
            wb.read_page(body, HOME, SCOPES)
        self.assertEqual(error.exception.reason, "redirect")
        self.assertEqual(str(error.exception), "/deal")
        self.assertEqual(error.exception.status, 301)

    def test_empty_and_error_pages(self):
        for snippet, reason in [(b"<script>load()</script>", "partial_content"),
                                (b"<title>Wayback Machine</title>", "replay_error"),
                                (b"<title>Access Denied</title>", "access_restricted")]:
            with self.subTest(reason=reason), self.assertRaises(wb.Failure) as error:
                wb.read_page(b"<html>" + snippet + b"<body></body></html>", HOME, SCOPES)
            self.assertEqual(error.exception.reason, reason)

    def test_memento_time_is_independent_of_request(self):
        client = Mock()
        row = dict(zip(HEADER, sample()))
        meta = dict(final=wb.replay_url(row), content_type="text/html",
                    memento="Sat, 17 Jan 2026 04:06:36 GMT")
        client.get.return_value = meta, b"<html><body>Offer terms apply while supplies last.</body></html>"
        page = wb.fetch_snapshot(client, row, ZONE, SCOPES)
        self.assertEqual(page["requested_timestamp"], STAMP)
        self.assertEqual(page["timestamp"], "20260117040636")
        self.assertEqual(page["captured_at_local"], "2026-01-16T20:06:36-08:00")
        self.assertIn("/20260117040636/", page["archive_url"])

    def test_sitemap_and_child_scope(self):
        for tag, item in [("sitemapindex", "sitemap"), ("urlset", "url")]:
            xml = (f'<{tag} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                   f'<{item}><loc>https://www.example/us/page</loc></{item}>'
                   f'<{item}><loc>https://www.example/ca/page</loc></{item}></{tag}>')
            result = wb.read_sitemap(xml.encode(), HOME, SCOPES)
            self.assertEqual(result["sitemap"], tag)
            self.assertEqual(result["links"], [("https://www.example/us/page", "")])


class DiscoveryTests(unittest.TestCase):
    def make_run(self, path):
        args = SimpleNamespace(url=HOME, allow=[], timezone=ZONE.key, start=date(2026, 1, 1),
                               end=date(2026, 1, 31), depth="deep", workers=2, command="discover",
                               prefix=["pages/"], skip_sitemap=True, nearby=False, follow=1)
        return wb.Discovery(args, wb.Archive(path, offline=True))

    def test_discover_from_home_prefix_and_internal_links(self):
        def respond(url, kind="index"):
            if kind == "index":
                query = parse_qs(urlsplit(url).query)
                origin = "https://" + query["url"][0]
                if query["matchType"] == ["prefix"]:
                    origin += "special-offer"
                row = sample()
                row[1] = origin
                return {}, json.dumps([HEADER, row]).encode()
            if url.endswith(HOME):
                body = (b'<a href="/kit?ref=navi">Buy 3 Get 1 Free today while supplies last</a>'
                        b'<a href="/kit?utm_source=email">Shop now</a>'
                        b'<a href="/products/basic">Sale price</a>'
                        b'<a href="https://ca.example/promo">Canada Sale</a>')
            else:
                body = b'<a href="/launch">New release announcement and related promotions</a>'
            return dict(final=url, content_type="text/html", memento=None), b"<html><body>"+body+b"</body></html>"

        with TemporaryDirectory() as folder:
            run = self.make_run(folder)
            run.archive.get = respond
            run.home_rows = run.index(HOME)
            run.discover_pages()
            result = run.export()
            self.assertEqual(result["homepage_candidates_period"], 1)
            self.assertEqual(result["candidates_period"], 3)
            self.assertEqual(run.pages[HOME + "kit"]["valid_replays"], 1)
            self.assertIn("prefix", run.pages[HOME + "pages/special-offer"]["sources"])
            self.assertIn("linked_page", run.pages[HOME + "launch"]["sources"])

    def test_no_capture_is_not_a_failed_query(self):
        with TemporaryDirectory() as folder:
            run = self.make_run(folder)
            run.index(HOME)
            self.assertEqual(run.gaps[-1]["reason"], "cache_miss")
            run.archive.get = Mock(return_value=({}, b"[]"))
            run.index(HOME)
            self.assertEqual(run.gaps[-1]["reason"], "no_capture")
            run.archive.get.side_effect = wb.Failure("index_error", "503", 503)
            run.index(HOME)
            self.assertEqual([g["reason"] for g in run.gaps[-2:]], ["index_error"] * 2)
            self.assertEqual(run.export()["status"], "unavailable")

    def test_retry_after_and_offline_reuse(self):
        with TemporaryDirectory() as folder, patch.object(wb, "build_opener") as build:
            session = build.return_value
            response = session.open.return_value.__enter__.return_value
            response.url, response.status = wb.CDX, 200
            response.headers = Message()
            response.read.return_value = gzip.compress(b"[]")
            wb.Archive(folder).get(wb.CDX)
            self.assertEqual(wb.Archive(folder, offline=True).get(wb.CDX)[1], b"[]")
            self.assertEqual(session.open.call_count, 1)
            self.assertEqual(wb.retry_after("25"), 25)
            self.assertEqual(wb.retry_after(None), 0)

    def test_split_index_is_reused_without_network(self):
        with TemporaryDirectory() as folder:
            run = self.make_run(folder)
            first, last = WINDOW
            mid = wb.utc(first) + (wb.utc(last) - wb.utc(first)) / 2
            halves = [(first, mid.strftime(wb.FMT)), ((mid + wb.timedelta(seconds=1)).strftime(wb.FMT), last)]
            for pair in halves:
                key = wb.CDX + wb.urlencode(wb.cdx_params(HOME, pair, "exact"), safe=",")
                p = Path(folder) / "indexes" / wb.hashlib.sha256(key.encode()).hexdigest()
                wb.write_json(p.with_suffix(".json"), {})
                wb.save(p.with_suffix(".bin"), json.dumps([HEADER, sample(pair[0])]).encode())
            self.assertEqual(len(run.index(HOME)), 2)
            self.assertTrue(run.queries[-1]["complete"])
            self.assertEqual(run.gaps, [])

    def test_archive_redirect_cannot_reach_live_site(self):
        redirect = wb.ArchiveRedirect()
        with self.assertRaises(wb.Failure) as error:
            redirect.redirect_request(None, None, 302, "Found", {}, HOME)
        self.assertEqual(error.exception.reason, "live_content")

    def test_wrong_market_and_mismatched_capture_do_not_fill_missing_day(self):
        with TemporaryDirectory() as folder:
            run = self.make_run(folder)
            run.home_rows = [dict(zip(HEADER, sample()))]
            meta = dict(final=wb.REPLAY + "20260102080000/" + HOME, content_type="text/html", memento=None)
            body = b'<html><body><a href="/sale">Special offer this week only. More details here</a></body></html>'
            run.archive.get = Mock(return_value=(meta, body))
            run.replay(run.home_rows, "homepage")
            coverage = run.export()
            self.assertIn("2026-01-01", coverage["days_without_verified_home"])
            self.assertNotIn("2026-01-02", coverage["days_without_verified_home"])
            self.assertEqual(coverage["gaps"]["timestamp_mismatch"], 1)
            meta["final"] = wb.REPLAY + STAMP + "/https://ca.example/"
            with self.assertRaises(wb.Failure) as error:
                wb.fetch_snapshot(run.archive, run.home_rows[0], ZONE, SCOPES)
            self.assertEqual(error.exception.reason, "market_mismatch")

    def test_nearby_rejects_wrong_market_and_date(self):
        with TemporaryDirectory() as folder:
            run = self.make_run(folder)
            for stamp, url, accepted in [(STAMP, HOME, True), ("20260301000000", HOME, False),
                                          (STAMP, "https://ca.example/", False)]:
                closest = dict(timestamp=stamp, available=True, status="200", url=wb.REPLAY + stamp + "/" + url)
                data = json.dumps({"archived_snapshots": {"closest": closest}}).encode()
                run.archive.get = Mock(return_value=({}, data))
                self.assertEqual(bool(run.nearby(HOME, STAMP)), accepted)


if __name__ == "__main__":
    unittest.main()
