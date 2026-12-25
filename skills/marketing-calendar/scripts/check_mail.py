"""Q218–Q223：对已通过结构校验的正式邮件和 Milled 缺口做只读检查。"""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


UTC = timezone.utc
_GAP_FIELD = {
    "milled_url_missing": "milled_url",
    "subject_missing": "subject",
    "sent_at_missing": "sent_at.original",
    "timezone_unknown": "sent_at.original_timezone",
    "cta_unresolved": "cta.url",
    "screenshot_failed": "screenshot",
}


def detail_key(url):
    """Q220、Q329 共用详情身份。仅忽略展示、跟踪参数、片段及参数顺序。"""
    parts = urlsplit(url)
    milled = parts.hostname in {"milled.com", "www.milled.com"}
    query = sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                   if not k.lower().startswith("utm_") and k.lower() not in {"gclid", "fbclid"}
                   and not (milled and (k, v) == ("view", "expanded")))
    host = parts.netloc.lower().removesuffix(":443" if parts.scheme == "https" else ":80")
    return parts.scheme, host, parts.path.rstrip("/"), tuple(query)


def _zone(name):
    if not name:
        return None
    if name in {"UTC", "Z", "GMT"}:
        return UTC
    offset = re.fullmatch(r"(?:UTC|GMT)?([+-])(\d{1,2})(?::?([0-5]\d))?", name)
    if offset and int(offset[2]) < 24:
        delta = timedelta(hours=int(offset[2]), minutes=int(offset[3] or 0))
        return timezone(delta if offset[1] == "+" else -delta)
    try:
        return ZoneInfo(name)
    except (ValueError, OSError, ZoneInfoNotFoundError):
        return None


def _timestamp(raw):
    # Python 3.10 需要显式偏移，小数秒只接受三位或六位。
    value = re.sub(r"\.(\d+)", lambda m: "." + m[1][:6].ljust(6, "0"), raw)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _wall_instants(value, zone):
    """往返 UTC 排除春季跳过的当地时间，保留秋季重复时间的两个可能值。"""
    options = set()
    for fold in (0, 1):
        instant = value.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        if instant.astimezone(zone).replace(tzinfo=None) == value:
            options.add(instant)
    return options


def _date_bounds(sent, market, path, report):
    """返回可能的市场当地日期边界。日期精度不足时不补写任何时刻。"""
    raw = sent["original"]
    if not raw:
        return None
    original = _timestamp(raw)
    local = _timestamp(sent["local"]) if sent["local"] else None
    zone = _zone(sent["original_timezone"])
    if sent["original_timezone"] and not zone:
        report("warning", "Q219", path + ".original_timezone", "原时区名称无法识别，需复核原始时间。")

    if local and market and local.astimezone(market).utcoffset() != local.utcoffset():
        report("error", "Q219", path + ".local", "发送时的 UTC 偏移与市场时区不符。")

    if original.tzinfo:
        if zone and original.astimezone(zone).utcoffset() != original.utcoffset():
            report("error", "Q219", path + ".original_timezone", "原始时间的偏移与所填原时区不符。")
        instants = {original.astimezone(UTC)}
    elif len(raw) == 10 or not zone:
        # 仅按可能的最早、最晚时刻判定期内归属。未知时区保留两侧余量。
        end = original.replace(hour=23, minute=59, second=59) if len(raw) == 10 else original
        if zone:
            instants = {original.replace(tzinfo=zone), end.replace(tzinfo=zone)}
        else:
            instants = {original.replace(tzinfo=UTC) - timedelta(days=1),
                        end.replace(tzinfo=UTC) + timedelta(days=1)}
    else:
        instants = _wall_instants(original, zone)
        if not instants:
            report("error", "Q219", path + ".original", "该当地时间在原时区不存在。")
            return None
        if len(instants) > 1:
            report("error" if local else "warning", "Q219", path,
                   "夏令时切换造成原始时间歧义，应明确偏移或留空 local 并复核。")

    if len(instants) == 1:
        if local and local.astimezone(UTC) not in instants:
            report("error", "Q219", path + ".local", "当地时间与原始时间不是同一时刻。")
        elif not local and market:
            report("error", "Q219", path + ".local", "可确定发送时刻，应填写市场当地时间。")
    if not market:
        return None
    days = [dt.astimezone(market).date().isoformat() for dt in instants]
    return min(days), max(days)


def _sent_at(sent, market, path, report):
    try:
        return _date_bounds(sent, market, path, report)
    except (ValueError, OverflowError):
        report("error", "Q219", path, "发送日期、时间或偏移无效，或换算超出日期范围。")
        return None  # 此时仅跳过依赖该日期的调研期判断。


def _screenshot(mail, fields, path, root, depth, report):
    value = mail["screenshot"]
    if not value:
        if depth == "deep" and ("screenshot" not in fields or mail["collection_status"] != "partial"):
            report("error", "Q221", path, "深度调研缺少长截图，须将该邮件标为 partial 并记录截图缺口。")
        elif depth is None:
            report("skip", "Q221", path, "未指定调研深度，跳过长截图要求。")
        return
    image = Path(value)
    if image.is_absolute() or ".." in image.parts or image.stem != mail["id"]:
        report("error", "Q221", path, "截图应使用交付目录内的相对路径，文件名须与邮件 ID 一致。")
        if root is not None:
            return
    if root is None:
        report("skip", "Q221", path, "未提供交付目录，跳过截图文件检查。")
        return
    try:
        base = root.resolve()
        target = (base / image).resolve()
        if not target.is_relative_to(base) or not target.is_file():
            report("error", "Q221", path, "交付目录内找不到该截图，或实际路径越界。")
    except (OSError, ValueError, RuntimeError):
        report("error", "Q221", path, "无法解析或访问截图路径。")


def _missing(mail, field):
    if field == "sent_at":
        return mail[field]["original"] is None
    if field == "email_type":
        return mail[field]["primary"] is None
    value = mail
    for part in field.split("."):
        if value is None:
            return True
        value = value[part]
    return value is None or value == []


def _listed(field, missing_fields):
    return field in missing_fields or field.split(".")[0] in missing_fields


def _gaps(coverage, emails, market, report):
    mails = {m["id"]: m for m in emails}
    fields = defaultdict(set)
    reasons = set()
    archive = False
    for index, gap in enumerate(coverage["gaps"]):
        path = f"coverage.milled.gaps[{index}]"
        if gap["scope"] == "archive":
            archive = True
            if gap["start_date"] > gap["end_date"]:
                report("error", "Q202", path, "档案缺口的开始日不得晚于结束日。")
            continue
        if gap["scope"] == "unresolved":
            _sent_at(gap["sent_at"], market, path + ".sent_at", report)
            continue
        mid = gap["email_id"]
        if mid not in mails or mails[mid]["collection_status"] != "partial":
            report("error", "Q222", path + ".email_id", "单封缺口必须引用已收录的 partial 邮件。")
            continue
        key = (mid, gap["reason"])
        if key in reasons:
            report("error", "Q222", path, "同一邮件的同一缺失原因应合并为一条缺口。")
        reasons.add(key)
        fields[mid].update(gap["missing_fields"])
        expected = _GAP_FIELD.get(gap["reason"])
        if expected and not _listed(expected, gap["missing_fields"]):
            report("error", "Q222", path + ".missing_fields", f"该缺口原因应对应缺失字段 {expected}。")
        for j, field in enumerate(gap["missing_fields"]):
            if not _missing(mails[mid], field):
                report("error", "Q222", f"{path}.missing_fields[{j}]", f"{mid} 已填写 {field}。")
    if coverage["status"] in {"partial", "archive_not_found", "access_restricted", "failed"} and not archive:
        report("error", "Q223", "coverage.milled.gaps", "档案未查全，应记录未覆盖区间及原因。")
    for index, mail in enumerate(emails):
        mid = mail["id"]
        path = f"emails[{index}]"
        if mail["collection_status"] == "partial" and mid not in fields:
            report("error", "Q222", path, "缺少与该 partial 邮件对应的单封缺口。")
            continue
        if not mail["milled_url"] and (mid, "milled_url_missing") not in reasons:
            report("error", "Q222", path + ".milled_url", "缺少详情链接时须记录 milled_url_missing 和替代来源。")
        required = ["subject", "milled_url", "sent_at.original", "email_type.primary"]
        if mail["cta"] and mail["cta"]["status"] == "unresolved":
            required.append("cta.url")
        for name in required:
            if _missing(mail, name) and not _listed(name, fields[mid]):
                report("error", "Q222", path + "." + name, "缺失字段未列入本封邮件的缺口。")
    return fields


def check_mail(data, report, *, root=None, depth=None):
    """检查关联、发送时间、排序去重、截图和覆盖缺口，不更改调研数据。"""
    campaigns = {c["id"] for c in data["campaigns"] if c["level"] == "L1"}
    releases = {r["id"] for r in data["new_releases"]}
    period = data["metadata"]["period"]
    market = _zone(data["metadata"]["timezone"])
    fields = _gaps(data["coverage"]["milled"], data["emails"], market, report)
    seen = {}
    previous = None
    for i, mail in enumerate(data["emails"]):
        path = f"emails[{i}]"
        mid = mail["id"]
        if mail["campaign_id"] is not None and mail["campaign_id"] not in campaigns:
            report("error", "Q218", path + ".campaign_id", "邮件只能关联已收录的 L1 主活动。")
        if mail["new_release_id"] is not None and mail["new_release_id"] not in releases:
            report("error", "Q218", path + ".new_release_id", "关联的新品发布不存在。")
        sent = mail["sent_at"]
        bounds = _sent_at(sent, market, path + ".sent_at", report)
        if not mail["campaign_id"] and not mail["new_release_id"] and market:
            if not sent["original"] or (bounds and (bounds[0] < period["start"] or bounds[1] > period["end"])):
                report("error", "Q218", path, "发送日期在调研期外或归属未明，须有明确的主活动或新品关联。")
        if mid != f"M{i + 1:03d}":
            report("error", "Q220", path + ".id", f"按发送顺序应编号为 M{i + 1:03d}。")
        if mail["milled_url"]:
            key = detail_key(mail["milled_url"])
            if key in seen:
                report("error", "Q220", path + ".milled_url", f"与 {seen[key]} 的详情页链接重复。")
            seen[key] = mid
        _screenshot(mail, fields[mid], path + ".screenshot", root, depth, report)
        if sent["local"]:
            try:
                order = (0, _timestamp(sent["local"]).astimezone(UTC))
            except (ValueError, OverflowError):
                continue  # Q219 已报告错误。
        else:
            order = (1, sent["original"]) if sent["original"] else (2, "")
        if previous and order < previous:
            report("error", "Q220", path + ".sent_at", "先按当地发送时间升序，再按原始时间升序，时间缺失的排最后。")
        previous = order
