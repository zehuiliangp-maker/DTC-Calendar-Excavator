"""将 0.6、0.7 或 0.8 结果另存为新版官网 JSON，保留原文件。"""

import argparse
import json
from pathlib import Path
import re

from render import SCHEMA_VERSION, _invalid_number, _object
from check_releases import PHASES
from validate import validate


# 旧版没有权益分组。仅映射含义已知的类型，保留原顺序及每一项的事实字段。
GROUPS = {
    "highlights": {"check_in", "daily_check_in", "quiz", "spin_to_win", "prize_draw",
                   "daily_flash_sale", "points_prize_draw", "prize_coupon"},
    "membership": {"signup", "registration", "registration_reward", "points_earning",
                   "multiple_credits", "points_multiplier", "points_redemption",
                   "points_purchase", "member_price"},
    "referral_subscription": {"referral", "referral_coupon", "subscription", "subscription_coupon",
                              "subscription_reward", "subscriber_coupon", "subscriber_prize_draw",
                              "recurring_order_discount"},
    "services": {"shipping", "free_shipping", "expedited_shipping", "installation_discount",
                 "installation_service", "price_match", "extended_warranty"},
    "purchase": {"category_discount", "coupon", "rebate", "tiered_gift", "gift_with_purchase",
                 "automatic_discount", "bulk_discount", "buy_three_get_one_free", "buy_x_get_y",
                 "quantity_discount", "multi_buy_discount", "spend_discount", "first_order_reward",
                 "cashback", "trade_in", "gift_card"},
}


def _upgrade_benefit(item):
    kind = item["type"]
    if "evidence_ids" in item:
        raise ValueError("旧版权益不应已有 evidence_ids，请检查原始版本")
    if "group" not in item:
        group = next((name for name, kinds in GROUPS.items() if kind in kinds), None)
        if not group:
            raise ValueError(f"请先在输入副本中为 {kind} 补充经核实的 group")
        item["group"] = group
    if "title" not in item:
        # 重现 0.6 模板的标题，不从其他活动推断奖励。
        labels = {"tiered_gift": "Gifts with purchase", "daily_flash_sale": "Daily Flash Sale"}
        title = labels.get(kind, kind.replace("_", " ").capitalize())
        item["title"] = item["scope"] if item.get("reward") and item.get("scope") else title
    item["evidence_ids"] = [item.pop("evidence_id")]


def migrate(source: Path, output: Path):
    raw = source.read_text(encoding="utf-8-sig")
    data = json.loads(raw, object_pairs_hook=_object, parse_constant=_invalid_number)
    if not isinstance(data, dict) or not isinstance(data.get("metadata"), dict):
        raise ValueError("缺少 metadata 对象")
    meta = data["metadata"]
    version = meta.get("schema_version")
    if version not in ("0.6.0-draft", "0.7.0-draft", "0.8.0-draft"):
        raise ValueError("仅支持迁移 0.6.0-draft、0.7.0-draft 或 0.8.0-draft")
    data.pop("emails", None)
    if isinstance(data.get("coverage"), dict):
        data["coverage"].pop("milled", None)
    if version == "0.6.0-draft":
        for campaign in data["campaigns"]:
            for item in campaign["mechanics"]:
                _upgrade_benefit(item)
        for decision in data["decisions"]:
            decision["field"] = re.sub(
                r"^(mechanics(?:\.\d+|\[\d+\]))\.evidence_id$", r"\1.evidence_ids[0]",
                decision["field"])
    for release in data["new_releases"]:
        if "observations" in release or "phase_reviews" in release:
            raise ValueError("旧版新品已有观察或阶段复核字段，请先核对输入版本")
        # 旧阶段可能含计划或首末快照推定。迁移不擅自改判，也不伪造观察。
        release["observations"] = []
        release["phase_reviews"] = [
            dict(phase=phase, product_ids=[p["id"] for p in release["products"]],
                 status="not_checked", summary="This phase has not been reviewed under Q331.",
                 evidence_ids=[])
            for phase in PHASES
        ]
    meta.update(schema_version=SCHEMA_VERSION, rules_revision="Q1-Q331")
    errors = [f for f in validate(data) if f.level == "error"]
    if errors:
        first = errors[0]
        raise ValueError(f"迁移结果有 {len(errors)} 项错误，首项 {first.path} {first.message}")
    payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with output.open("x", encoding="utf-8") as dest:
        dest.write(payload)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("-o", "--output", type=Path, required=True, help="新路径，不覆盖已有文件")
    args = cli.parse_args()
    try:
        migrate(args.input, args.output)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        cli.error(str(exc))
    print(f"已生成 {args.output}。请复核新品阶段、权益、证据及相对路径。迁移未自动补充新品观察。")


if __name__ == "__main__":
    main()
