"""Layout ownership, item identity and scoped price checks (Q176–179, Q205–217, Q326)."""

from collections import defaultdict
from itertools import combinations
from pathlib import Path


def _positions(rows, path, supplemental, report):
    last = 0
    for i, row in enumerate(rows, 1):
        # Unpriced products can have a name only. They still occupy a position.
        position = row.get("position", last + 1)
        if position <= last or (not supplemental and position != i):
            report("error", "Q214", f"{path}[{i-1}]", f"位置 {position} 不符合来源顺序")
        last = position


def _sections(campaigns, root, report):
    sections = {}
    for i, c in enumerate(campaigns):
        path = f"campaigns[{i}]"
        layouts = [(path, c), *((f"{path}.supplemental_layouts[{j}]", layout)
                               for j, layout in enumerate(c.get("supplemental_layouts", [])))]
        for prefix, layout in layouts:
            _positions(layout["sections"], prefix + ".sections", layout is not c, report)
            for j, section in enumerate(layout["sections"]):
                sid = section["section_id"]
                here = f"{prefix}.sections[{j}]"
                _positions(section["products"], here + ".products", layout is not c, report)
                if sid in sections:
                    report("error", "Q176", here, f"重复板块 ID {sid}")
                sections[sid] = (c["id"], {p.get("item_id") for p in section["products"]})
                if section.get("screenshot"):
                    shot = Path(section["screenshot"])
                    if shot.is_absolute() or ".." in shot.parts:
                        report("error", "Q214", here, "截图路径必须位于交付目录")
                    elif root is not None:
                        file = (root / shot).resolve()
                        if not file.is_relative_to(root.resolve()) or not file.is_file():
                            report("error", "Q214", here, f"无法在交付目录核实截图 {shot}")
    return sections


def _offer_sets(campaign, path):
    yield path + ".offers", campaign["offers"]
    for j, mechanic in enumerate(campaign["mechanics"]):
        for k, day in enumerate(mechanic.get("daily_offers", [])):
            yield f"{path}.mechanics[{j}].daily_offers[{k}].offers", day["offers"]


def _check_rounds(group, path, report):
    # A scope is one campaign or one local day of one daily rotation.
    seen = {int(o["round_id"][1:]) for o in group if o.get("round_id")}
    if sorted(seen) != list(range(1, len(seen) + 1)):
        report("error", "Q206", path, "已知轮次应从 F01 连续编号")
    by_item = defaultdict(list)
    for i, offer in enumerate(group):
        item = offer["item_id"]
        here = f"{path}[{i}]"
        if offer["price_type"] == "regular_min":
            key = (item, "regular")
            if key in by_item:
                report("error", "Q216", here, f"{item} 在同场有多条普通最低价")
        else:
            key = (item, "flash", offer["is_from"], tuple(sorted(offer.get("conditions", []))))
        by_item[key].append((here, offer))

    for key, items in by_item.items():
        if key[1] == "regular":
            continue
        for (_, a), (here, b) in combinations(items, 2):
            x, y = a["round_id"], b["round_id"]
            different = a["sale_price"] != b["sale_price"]
            if x and y:
                if x == y:
                    issue = "同轮同条件异价" if different else "同轮重复报价"
                    report("error", "Q209" if different else "Q205", here, f"{key[0]} {x} {issue}")
            elif different:
                report("warning", "Q209", here,
                       f"{key[0]} 报价 {a['sale_price']} 与 {b['sale_price']} 的轮次关系不明")
            elif a == b:
                report("error", "Q205", here, f"{key[0]} 完全重复的报价及来源")


def check_products(data, evidence, root, report):
    sections = _sections(data["campaigns"], root, report)
    brand = data["metadata"]["brand"].strip().casefold() + " "
    ids, combinations_by_id = {}, {}
    for i, campaign in enumerate(data["campaigns"]):
        owners = {campaign["id"], campaign["parent_id"]}
        bulk_items = set()
        for j, price in enumerate(campaign.get("bulk_prices", [])):
            here = f"campaigns[{i}].bulk_prices[{j}]"
            item = price["item_id"]
            if item in bulk_items:
                report("error", "Q326", here + ".item_id", f"{item} 在同场有多条批量起价")
            bulk_items.add(item)
            if not any(owner in owners and item in items for owner, items in sections.values()):
                report("error", "Q326", here + ".item_id", f"在本场或直接父活动的布局中找不到 {item}")
            source = evidence.get(price["evidence_ids"][0])
            if source and not source["type"].startswith("campaign_"):
                report("error", "Q215", here + ".evidence_ids[0]", f"批量起价来源 {source['id']} 不是活动页")
        for path, group in _offer_sets(campaign, f"campaigns[{i}]"):
            _check_rounds(group, path, report)
            for j, offer in enumerate(group):
                sid, item = offer["section_id"], offer["item_id"]
                here = f"{path}[{j}]"
                if sid not in sections or sections[sid][0] not in owners or item not in sections[sid][1]:
                    report("error", "Q215", here, f"在本场或直接父活动的板块 {sid} 找不到 {item}")
                source = evidence.get(offer["evidence_id"])
                if source and not source["type"].startswith("campaign_"):
                    report("error", "Q215", here, f"报价来源 {source['id']} 不是活动页")
                parts = [offer["product"], *offer["bundle_items"]]
                signature = tuple(sorted(" ".join(p.casefold().split()).removeprefix(brand) for p in parts))
                first_id = ids.setdefault(signature, item)
                if first_id != item:
                    report("error", "Q178", here, f"相同销售组合使用多个编号 {first_id}、{item}")
                previous = combinations_by_id.setdefault(item, signature)
                if previous != signature:
                    # Different wording alone cannot prove that two models differ.
                    if len(previous) != len(signature):
                        report("error", "Q177", here, f"{item} 的套装组成不一致")
                    else:
                        report("warning", "Q179", here, f"{item} 的名称或规格不同，需核对原文")
