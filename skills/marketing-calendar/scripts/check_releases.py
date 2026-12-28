"""Q331. Check observation scope, phase coverage and the order of actual captures."""

from datetime import datetime


PHASES = ("pre_launch", "launch_offers", "regular_sales")


def _check_window(item, path, evidence, zone, report):
    window = item["window"]
    refs = (window["from_evidence_id"], window["to_evidence_id"])
    if not set(refs).issubset(item["evidence_ids"]):
        report("error", "Q331", path, "切换前后的两条证据均须列入本项 evidence_ids")
    if not all(ref in evidence for ref in refs):
        return  # Q212 reports missing references at the exact field.
    try:
        before, after = (datetime.fromisoformat(evidence[ref]["captured_at"].replace("Z", "+00:00"))
                         for ref in refs)
        if before >= after:
            report("error", "Q331", path, "前一份快照的实际时刻须早于后一份")
        elif "date" in item and zone:
            start, end = (t.astimezone(zone).date().isoformat() for t in (before, after))
            if not start <= item["date"] <= end:
                report("error", "Q331", path, f"候选日不在市场当地观察范围 {start} 至 {end} 内")
    except (ValueError, OverflowError):
        report("error", "Q331", path, "无法换算快照时间，请核对 captured_at 与市场时区")


def check_releases(releases, evidence, zone, report):
    for i, release in enumerate(releases):
        path = f"new_releases[{i}]"
        models = {model["id"] for model in release["products"]}
        pending = {(mid, phase) for mid in models for phase in PHASES}
        for group in ("phase_reviews", "observations"):
            for j, item in enumerate(release[group]):
                here = f"{path}.{group}[{j}]"
                for mid in item["product_ids"]:
                    key = (mid, item["phase"])
                    if mid not in models:
                        report("error", "Q182", here, f"型号 {mid} 不属于本次发布")
                    elif group == "phase_reviews":
                        if key not in pending:
                            report("error", "Q331", here, f"型号 {mid} 重复复核 {item['phase']}")
                        pending.discard(key)
                if "campaign_id" in item and item["campaign_id"] not in release["campaign_ids"]:
                    report("error", "Q185", here, "观察关联的促销未列入发布关联")
                if "window" in item:
                    _check_window(item, here + ".window", evidence, zone, report)
        for mid, phase in sorted(pending):
            report("error", "Q331", path + ".phase_reviews", f"缺少型号 {mid} 的 {phase} 复核结论")
