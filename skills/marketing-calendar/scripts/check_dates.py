"""Compare known local calendar dates, retaining the basis of each endpoint."""

from itertools import combinations


def _dates(record):
    return record["start"]["date"], record["end"]["date"]


def _ordered(record, path, report):
    start, end = _dates(record)
    if not start or not end:
        report("skip", "Q210", path, "起止端点不全，仅跳过区间顺序比较")
    elif start > end:
        report("error", "Q200", path, f"开始日 {start} 晚于结束日 {end}")


def _outside(day, span):
    """Return a boundary that proves exclusion, even for an open interval."""
    start, end = _dates(span)
    if start and day < start:
        return span["start"]
    if end and day > end:
        return span["end"]
    return None


def _bounds(child, parent, path, report, rule="Q192"):
    for key in ("start", "end"):
        point = child[key]
        if not point["date"]:
            continue
        boundary = _outside(point["date"], parent)
        if not boundary or (rule == "Q188" and boundary["basis"] != "explicit"):
            continue
        certain = rule == "Q192" and point["basis"] == boundary["basis"] == "explicit"
        report("error" if certain else "warning", rule, f"{path}.{key}",
               f"{point['date']} 超出所属记录的边界 {boundary['date']}")


def _overlap(a, b):
    # Two known points in the other interval, or a provable shared endpoint.
    for one, other in ((a, b), (b, a)):
        lo, hi = _dates(other)
        for day in _dates(one):
            if day and (day in (lo, hi) or (lo and hi and lo <= day <= hi)):
                return True
    return False


def _check_periods(periods, campaign, path, report):
    for i, period in enumerate(periods):
        here = f"{path}.periods[{i}]"
        _ordered(period, here, report)
        kind = period["period_type"]
        if kind in ("participation", "unknown"):
            _bounds(period, campaign, here, report, "Q192" if kind == "participation" else "Q197")

    for (i, a), (j, b) in combinations(enumerate(periods), 2):
        if a["period_type"] == b["period_type"] and a.get("label") == b.get("label") and _overlap(a, b):
            duplicate = all(_dates(a)) and _dates(a) == _dates(b)
            report("error" if duplicate else "warning", "Q199", f"{path}.periods[{j}]",
                   f"与同用途、同标签时段 [{i}] " + ("完全重复" if duplicate else "日期重叠"))


def _mechanic(mechanic, campaign, path, report):
    periods = mechanic["periods"]
    _check_periods(periods, campaign, path, report)
    windows = [p for p in periods if p["period_type"] == "participation"]
    seen = set()
    for i, daily in enumerate(mechanic.get("daily_offers", [])):
        here = f"{path}.daily_offers[{i}].date"
        day = daily["date"]
        if day in seen:
            report("error", "Q204", here, f"同一玩法的 {day} 只能有一组报价")
        seen.add(day)
        edge = _outside(day, campaign)
        if edge:
            report("error" if edge["basis"] == "explicit" else "warning",
                   "Q203", here, f"{day} 超出所属活动档期")
        if any(lo and hi and lo <= day <= hi for lo, hi in map(_dates, windows)):
            continue
        excluded = [_outside(day, w) for w in windows]
        if not excluded or not all(excluded):
            report("skip", "Q203", here, f"无法判断 {day} 是否在参与期内")
        else:
            certain = all(e["basis"] == "explicit" for e in excluded)
            report("error" if certain else "warning", "Q203", here, f"{day} 在所有参与期之外")


def _release(release, campaigns, path, report):
    products = {model["id"] for model in release["products"]}
    used = {mid for item in release["observations"] for mid in item["product_ids"]}
    for i, stage in enumerate(release["stages"]):
        here = f"{path}.stages[{i}]"
        _ordered(stage, here, report)
        _bounds(stage, release, here, report, "Q188")
        used.update(stage["product_ids"])
        for model in stage["product_ids"]:
            if model not in products:
                report("error", "Q182", here, f"型号 {model} 不属于本次发布")
        if "campaign_id" not in stage:
            continue
        cid = stage["campaign_id"]
        if cid not in release["campaign_ids"]:
            report("error", "Q185", here, f"阶段促销 {cid} 未列入发布关联")
        if cid in campaigns:
            lo, hi = _dates(campaigns[cid])
            start, end = _dates(stage)
            if (hi and start and hi < start) or (end and lo and end < lo):
                report("warning", "Q187", here, f"发布阶段与促销 {cid} 无交集")

    for model in sorted(products - used):
        report("warning", "Q181", path, f"型号 {model} 未关联任何阶段或观察，请复核官网缺口")

    for key, extreme in (("start", min), ("end", max)):
        point = release[key]
        if point["basis"] == "explicit":
            continue
        candidates = [stage[key] for stage in release["stages"] if stage[key]["date"]]
        if candidates:
            date = extreme(p["date"] for p in candidates)
            if not point["date"]:
                report("error", "Q191", f"{path}.{key}", f"存在已知阶段端点 {date}")
            elif point["date"] != date or not any(
                p["date"] == date and p["evidence_id"] == point["evidence_id"] for p in candidates
            ):
                report("error", "Q190", f"{path}.{key}", f"推算日期或依据不符，应取阶段极值 {date} 及其证据")
        elif point["date"]:
            report("error", "Q189", f"{path}.{key}", "没有同侧阶段日期，不能计算发布边界")


def check_dates(data, campaigns, report):
    period = data["metadata"]["period"]
    if period["start"] > period["end"]:
        report("error", "Q200", "metadata.period", "调研期开始日晚于结束日")
    for i, campaign in enumerate(data["campaigns"]):
        path = f"campaigns[{i}]"
        _ordered(campaign, path, report)
        parent = campaigns.get(campaign["parent_id"])
        if parent and parent["level"] == "L1":
            _bounds(campaign, parent, path, report)
        if "coupon_terms" in campaign:
            _check_periods(campaign["coupon_terms"]["periods"], campaign, path + ".coupon_terms", report)
        for j, mechanic in enumerate(campaign["mechanics"]):
            _mechanic(mechanic, campaign, f"{path}.mechanics[{j}]", report)
    for i, release in enumerate(data["new_releases"]):
        path = f"new_releases[{i}]"
        _ordered(release, path, report)
        _release(release, campaigns, path, report)
