"""将已按结果规范和跨记录指南校验的 result.json 渲染为离线 HTML。"""

import argparse
from base64 import b64encode
from calendar import monthrange
from datetime import date
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Optional


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "report-template.html"
LOGOS = TEMPLATE.parent / "logos"
PRODUCTS = TEMPLATE.parent / "products"
RELEASE_MARKER = "{{RELEASE_VIEW}}"
IMAGE_TYPES = {
    ".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".webp": "image/webp",
}
MARKER = "{{RESULT_JSON}}"
LOGO_MARKER = "{{BRAND_LOGO}}"
MONTH_MARKER = "{{MONTH_DAYS}}"
GITHUB_PROFILE = "https://github.com/zehuiliangp-maker"
FOOTER_LINKS = {
    "{{REPOSITORY_URL}}": f"{GITHUB_PROFILE}/DTC-Calendar-Excavator",
    "{{PROFILE_URL}}": GITHUB_PROFILE,
}
SCHEMA_VERSION = "0.9.0-draft"


def _object(pairs):
    """拒绝重复键，防止后一个值悄悄替换前一个值。"""
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"JSON 字段重复：{key}")
        obj[key] = value
    return obj


def _invalid_number(value):
    raise ValueError(f"无效的 JSON 数字：{value}")


def _check_input(data):
    """检查渲染入口所需的结构。完整 Schema 和跨记录校验在渲染前进行。"""
    if not isinstance(data, dict) or not isinstance(data.get("metadata"), dict):
        raise ValueError("缺少 metadata 对象")
    meta = data["metadata"]
    if meta.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"metadata.schema_version 必须为 {SCHEMA_VERSION}，请先迁移旧版数据")
    for key in ("brand", "market", "timezone", "currency"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"metadata.{key} 必须是非空字符串")
    if not re.fullmatch("[A-Z]{3}", meta["currency"]):
        raise ValueError("metadata.currency 必须为三位大写货币代码")

    period = meta.get("period")
    if not isinstance(period, dict):
        raise ValueError("缺少 metadata.period 对象")
    for key in ("start", "end"):
        value = period.get(key)
        try:
            if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                raise ValueError
        except ValueError:
            raise ValueError(f"metadata.period.{key} 必须是有效的 YYYY-MM-DD 日期") from None
    if period["start"] > period["end"]:
        raise ValueError("metadata.period.start 不得晚于 end")

    # 整份 JSON 都会嵌入 HTML，必须拒绝已移除的字段。
    arrays = ("campaigns", "new_releases", "evidence", "decisions")
    if set(data) != {"metadata", *arrays, "coverage"}:
        raise ValueError("顶层字段与当前版本不符，请先校验或迁移数据")
    for key in arrays:
        rows = data.get(key)
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} 必须是对象数组")
    coverage = data.get("coverage")
    if (not isinstance(coverage, dict) or set(coverage) != {"wayback"}
            or not isinstance(coverage["wayback"], dict)):
        raise ValueError("coverage 必须且仅能包含 wayback 对象")


def _logo_uri(brand: str, logo: Optional[Path]) -> str:
    """只嵌入本地图片。品牌名只用于匹配已有文件，不用作路径。"""
    if logo is None:
        key = brand.strip().casefold()
        for path in sorted(LOGOS.glob("*")):
            if path.stem.casefold() == key and path.suffix.lower() in IMAGE_TYPES and path.is_file():
                logo = path
                break
        else:
            return ""
    return _image_uri(logo)


def _image_uri(path: Path) -> str:
    mime = IMAGE_TYPES.get(path.suffix.lower())
    if not mime:
        raise ValueError("Logo 仅支持 PNG、SVG、JPEG 或 WebP 图片")
    image = path.read_bytes()
    if not image:
        raise ValueError("Logo 文件为空")
    if mime == "image/svg+xml":
        image = image.replace(b"\r\n", b"\n")
    return f"data:{mime};base64,{b64encode(image).decode('ascii')}"


def _month_days(period: dict) -> str:
    """按自然月给两条时间轴提供列数，首尾月仍保留调研期以外的日期。"""
    start, end = (date.fromisoformat(period[key]) for key in ("start", "end"))
    first = start.year * 12 + start.month - 1
    last = end.year * 12 + end.month - 1
    return ",".join(str(monthrange(i // 12, i % 12 + 1)[1]) for i in range(first, last + 1))


# Stage labels are part of the report, not the research schema. A dated observation
# never creates a stage. Keep the model and campaign scope of each benefit.
STAGES = ("teaser", "early_bird", "pre_order", "official_launch")
BENEFITS = {
    "launch_notification": "Launch updates", "early_pricing_information": "Early pricing",
    "early_access": "Early access", "reservation": "Reservation",
    "exclusive_discount": "Exclusive discount", "reservation_discount": "Reservation discount",
    "deposit_credit": "Deposit credit", "price_lock": "Price lock",
    "giveaway_entry": "Prize draw", "free_gift": "Free gift", "bonus_points": "Bonus points",
    "extended_warranty": "Extended warranty", "price_protection": "Price protection",
    "launch_benefit": "Launch benefit", "launch_exclusive": "Launch exclusive",
    "launch_gift": "Launch gift", "early_bird": "Early bird offer",
    "super_early_bird": "Super early bird offer",
}


def _product_profiles(meta):
    """Match trusted local assets by market and model, never by report-local IDs."""
    catalog = json.loads((PRODUCTS / "catalog.json").read_text(encoding="utf-8"))
    return {
        row["name"].casefold(): row for row in catalog
        if all(row[k].casefold() == meta[k].strip().casefold() for k in ("brand", "market"))
    }


def _benefit_target(stages, obs):
    """Use existing stage rows only. Prefer the matching campaign over a shared series."""
    kind, cid = obs["kind"], obs.get("campaign_id")
    if kind not in BENEFITS or obs["basis"] in ("inferred", "planned") or obs["phase"] == "regular_sales":
        return None
    if not cid and (kind == "giveaway_entry" or
                    (kind == "exclusive_discount" and obs["phase"] == "pre_launch")):
        return None
    candidates = [s for s in stages if not cid or s["campaign_id"] == cid]
    if kind in ("launch_notification", "early_pricing_information", "early_access", "giveaway_entry"):
        order = ("teaser",)
    elif kind in ("super_early_bird", "early_bird", "price_protection"):
        order = ("early_bird", "official_launch")
    elif obs["phase"] == "pre_launch":
        order = ("early_bird", "teaser", "pre_order")
    elif kind in ("launch_gift", "extended_warranty"):
        order = ("official_launch", "pre_order", "early_bird")
    else:
        order = ("official_launch", "early_bird", "pre_order")
    # A pre-order with no known dates must not absorb the adjacent dated offer.
    eligible = [s for t in order for s in candidates if s["type"] == t]
    return next((s for s in eligible if s["start"] or s["end"]), eligible[0] if eligible else None)


def _stage_benefits(stages, observations, campaigns):
    """Use only product-scoped summaries. Repeated snapshots are not extra perks."""
    linked = {o["kind"] for o in observations if o.get("campaign_id")}
    confirmed = {(o["kind"], o.get("campaign_id")) for o in observations if o["basis"] == "explicit"}
    for obs in sorted(observations, key=lambda row: row["basis"] != "explicit"):
        kind, cid = obs["kind"], obs.get("campaign_id")
        if not cid and kind in linked:
            continue
        target = _benefit_target(stages, obs)
        if not target:
            continue
        campaign = campaigns.get(cid, {})
        # Tier names and deadlines alone aren't benefits. Prefer an exact model quote.
        if kind in ("early_bird", "super_early_bird") and (
                target.get("price") or not campaign.get("max_discount")):
            continue
        mechanics = campaign.get("mechanics", [])
        matches = [m for m in mechanics if m["evidence_ids"][0] == obs["evidence_ids"][0]]
        title = BENEFITS[kind]
        if len(matches) == 1 and kind not in ("launch_notification", "early_pricing_information",
                                               "giveaway_entry", "reservation_discount"):
            title = matches[0]["title"]
        perks = target["perks"]
        if any(label == title or detail == obs["summary"] for label, detail in perks):
            continue
        if obs["basis"] == "observed" and (kind, cid) in confirmed:
            continue
        perks.append([title, obs["summary"]])


def _model_price(campaign, product):
    """No bundle, flash, inferred or cross-model prices on the release card."""
    quotes = [o for o in campaign.get("offers", [])
              if o["product"] == product["name"] and not o["bundle_items"]
              and o["price_type"] == "regular_min"]
    if len(quotes) == 1:
        offer = quotes[0]
        return {key: offer[key] for key in ("sale_price", "is_from", "conditions") if key in offer}
    return None


def _model_stages(release, product, campaigns):
    stages = []
    for row in release["stages"]:
        if row["type"] not in STAGES or product["id"] not in row["product_ids"]:
            continue
        stages.append(dict(type=row["type"], start=row["start"]["date"], end=row["end"]["date"],
                           campaign_id=row.get("campaign_id"), perks=[]))
    # Prefer a dated entry for common benefits when a tier also has undated observations.
    stages.sort(key=lambda s: (STAGES.index(s["type"]), not (s["start"] or s["end"])))
    priced = set()
    for stage in stages:
        cid = stage["campaign_id"]
        if stage["type"] == "early_bird" and cid and cid not in priced:
            price = _model_price(campaigns.get(cid, {}), product)
            if price:
                stage["price"] = price
                priced.add(cid)
    observations = [o for o in release.get("observations", []) if product["id"] in o["product_ids"]]
    _stage_benefits(stages, observations, campaigns)
    starts = sorted({s["start"] for s in stages if s["start"]})
    for stage in stages:
        if stage["start"] and not stage["end"]:
            following = next((d for d in starts if d > stage["start"]), None)
            if following:
                stage.update(end=following, sharedBoundary=True)
        del stage["campaign_id"]
    return [s for s in stages if s["start"] or s["end"] or s["perks"] or s.get("price")]


def _release_view(data):
    """Build a display-only projection. Leave the full result and its dates unchanged."""
    campaigns = {c["id"]: c for c in data["campaigns"]}
    profiles = _product_profiles(data["metadata"]) if data["new_releases"] else {}
    models, dedicated = [], set()
    for index, release in enumerate(data["new_releases"]):
        names = [p["name"].casefold() for p in release["products"]]
        series = (release.get("series") or "").casefold()
        for s in release["stages"]:
            campaign = campaigns.get(s.get("campaign_id"))
            if not campaign:
                continue
            # A mixed sale can carry a single launch price alongside unrelated products.
            mixed = any(not any(name in o["product"].casefold() for name in names)
                        for o in campaign.get("offers", []))
            if not mixed or (series and series in campaign["name"].casefold()):
                dedicated.add(campaign["id"])
        for product in release["products"]:
            stages = _model_stages(release, product, campaigns)
            if not any(s["start"] or s["end"] for s in stages):
                continue
            model = dict(id=product["id"], name=product["name"], releaseIndex=index, stages=stages)
            profile = profiles.get(product["name"].casefold())
            if profile:
                model.update(capacity_wh=profile["capacity_wh"], output_w=profile["output_w"])
                if profile.get("image"):
                    model["image"] = _image_uri(PRODUCTS / profile["image"])
                    model["fit"] = profile.get("fit")
            models.append(model)
    return {"campaigns": sorted(dedicated), "models": models}


def _safe_script(value):
    return value.translate(str.maketrans({"<": r"\u003c", ">": r"\u003e", "&": r"\u0026"}))


def render_html(result_json: str, template: str, logo: Optional[Path] = None) -> str:
    """只替换一次数据占位符，保留原始 JSON 中的数值精度和字段顺序。"""
    for marker in (MARKER, LOGO_MARKER, MONTH_MARKER, RELEASE_MARKER, *FOOTER_LINKS):
        if template.count(marker) != 1:
            raise ValueError(f"模板中必须恰好有一个 {marker}")
    data = json.loads(result_json, object_pairs_hook=_object, parse_constant=_invalid_number)
    _check_input(data)
    # HTML 解析器也会识别 application/json 内的结束标签。用 JSON 转义保留原文。
    slots = {
        MARKER: _safe_script(result_json.strip()),
        LOGO_MARKER: _logo_uri(data["metadata"]["brand"], logo),
        MONTH_MARKER: _month_days(data["metadata"]["period"]),
        RELEASE_MARKER: _safe_script(json.dumps(_release_view(data), ensure_ascii=False, separators=(",", ":"))),
        **FOOTER_LINKS,
    }
    # Single pass: a marker inside either JSON block is literal user content.
    return re.sub("|".join(map(re.escape, slots)), lambda m: slots[m[0]], template)


def render_file(source: Path, output: Optional[Path] = None, logo: Optional[Path] = None) -> Path:
    """先在目标目录完整写出临时文件，再替换报告。"""
    source = Path(source)
    output = source.with_name("report.html") if output is None else Path(output)
    target = output.resolve()
    if target in (source.resolve(), TEMPLATE.resolve()):
        raise ValueError("输出路径不能覆盖输入 JSON 或报告模板")
    if (logo and target == logo.resolve()) or (target.parent == LOGOS.resolve() and target.exists()):
        raise ValueError("输出路径不能覆盖 Logo 素材")
    if target.parent == PRODUCTS.resolve() and target.exists():
        raise ValueError("输出路径不能覆盖新品素材")
    html = render_html(
        source.read_text(encoding="utf-8-sig"), TEMPLATE.read_text(encoding="utf-8"), logo
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        pending = Path(folder) / "report.html"
        pending.write_bytes(html.encode("utf-8"))
        pending.replace(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="已校验的 result.json 路径")
    parser.add_argument("--logo", type=Path, help="品牌 Logo 图片路径，默认按品牌名匹配内置图标")
    parser.add_argument("-o", "--output", type=Path, help="输出路径，默认写入输入文件同目录的 report.html")
    args = parser.parse_args()
    try:
        output = render_file(args.input, args.output, args.logo)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(output)


if __name__ == "__main__":
    main()
