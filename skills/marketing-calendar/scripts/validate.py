"""Validate a calendar without modifying it. Evidence interpretation stays with the reviewer."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from decimal import Decimal
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from check_dates import check_dates
from check_mail import check_mail
from check_products import check_products
from render import _invalid_number, _object

SCHEMA = Path(__file__).resolve().parents[1] / "schemas" / "result.schema.json"

# Q322–Q323. Follow visible copy, including collapsed sections. Mail stays in JSON.
REPORT_FIELDS = {
    "metadata", "campaigns", "mechanics", "tiers", "daily_offers", "offers",
    "supplemental_layouts", "sections", "products", "new_releases", "stages",
    "brand", "market", "name", "type", "scope", "reward",
    "title", "eligibility", "action", "coupon_terms", "periods", "label",
    "conditions", "bundle_items", "round_id",
}


@dataclass(frozen=True)
class Finding:
    level: str
    rule: str
    path: str
    message: str


@lru_cache(maxsize=1)
def _validator():
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError("缺少 jsonschema，请根据 requirements.txt 配置校验环境") from exc
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    formats = Draft202012Validator.FORMAT_CHECKER
    missing = {"date", "date-time", "uri"} - formats.checkers.keys()
    if missing:
        raise RuntimeError(f"缺少格式校验组件 {sorted(missing)}，请核对 requirements.txt")
    return Draft202012Validator(schema, format_checker=formats)


def _index(rows, field, path, rule, report, seen=None):
    if seen is None:
        seen = {}
    for i, row in enumerate(rows):
        key = row[field]
        if key in seen:
            report("error", rule, f"{path}[{i}].{field}", f"重复编号 {key}")
        seen[key] = row
    return seen


def _check_report_text(value, report, path=""):
    """Catch non-Latin letters. English wording still needs human review."""
    if isinstance(value, dict):
        if "section_id" in value and value.get("products") == []:
            return
        for key, item in value.items():
            if key not in REPORT_FIELDS:
                continue
            if key == "conditions" and "level" in value:
                continue  # Campaign-wide conditions stay in the JSON for both L1 and L2.
            if key == "type" and ("title" in value or "periods" not in value
                                  or (value.get("scope") and value.get("reward"))):
                continue  # Only legacy benefits can use type as the visible heading.
            if key == "products" and "stages" in value:
                models = {mid for stage in value["stages"] for mid in stage["product_ids"]}
                for i, model in enumerate(item):
                    if model["id"] in models:
                        _check_report_text(model, report, f"{path}.products[{i}]")
                continue
            _check_report_text(item, report, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _check_report_text(item, report, f"{path}[{i}]")
    elif isinstance(value, str) and not value.isascii():
        for char in value:
            if char.isalpha() and char not in "µμΩ" and not unicodedata.name(char, "").startswith("LATIN "):
                report("error", "Q322", path, "报告展示字段含非拉丁文字，请核对英文内容")
                break


def _links(data, campaigns, releases, report):
    models = {}
    for i, r in enumerate(data["new_releases"]):
        path = f"new_releases[{i}]"
        _index(r["products"], "id", path + ".products", "Q180", report, models)
        for cid in r["campaign_ids"]:
            if cid not in campaigns or r["id"] not in campaigns[cid]["new_release_ids"]:
                report("error", "Q184", path + ".campaign_ids", f"缺少促销 {cid} 或其反向引用")
    done = set()
    for i, c in enumerate(data["campaigns"]):
        path = f"campaigns[{i}]"
        for rid in c["new_release_ids"]:
            if rid not in releases or c["id"] not in releases[rid]["campaign_ids"]:
                report("error", "Q184", path + ".new_release_ids", f"缺少新品 {rid} 或其反向引用")
        for key in ("parent_id", "extension_of"):
            target = c.get(key)
            if target and campaigns.get(target, {}).get("level") != "L1":
                report("error", "Q211", path + "." + key, f"{target} 未指向有效 L1")
        chain = set()
        node = c
        while node and node["id"] not in done:
            if node["id"] in chain:
                report("error", "Q211", path + ".extension_of", f"延期引用在 {node['id']} 形成循环")
                break
            chain.add(node["id"])
            node = campaigns.get(node.get("extension_of"))
        done.update(chain)


def _references(value, evidence, path, report):
    """Walk all layouts, endpoints, tiers, offers and decision alternatives."""
    if isinstance(value, list):
        for i, item in enumerate(value):
            _references(item, evidence, f"{path}[{i}]", report)
    elif isinstance(value, dict):
        for key, item in value.items():
            here = f"{path}.{key}" if path else key
            if key.endswith("evidence_id"):
                if item is not None and item not in evidence:
                    report("error", "Q212", here, f"找不到官网证据 {item}")
            elif key in ("evidence_ids", "selected_evidence_ids"):
                for i, ref in enumerate(item):
                    if ref not in evidence:
                        report("error", "Q212", f"{here}[{i}]", f"找不到官网证据 {ref}")
            elif key in ("url", "snapshot_url", "source_url", "milled_url") and item:
                try:
                    parts = urlsplit(item)
                    if not parts.hostname or parts.username is not None or parts.port == 0:
                        raise ValueError
                except ValueError:
                    report("error", "schema", here, "网址缺少有效主机名、含凭据或端口无效")
            else:
                _references(item, evidence, here, report)


def _benefit_content(value):
    """Compare structured data, ignoring citations even on endpoints and daily offers."""
    if isinstance(value, dict):
        return tuple(sorted((key, _benefit_content(item)) for key, item in value.items()
                            if key not in ("evidence_id", "evidence_ids")))
    if isinstance(value, list):
        return tuple(_benefit_content(item) for item in value)
    return value


def _check_benefits(campaigns, report):
    for i, campaign in enumerate(campaigns):
        contents, titles = {}, {}
        for j, benefit in enumerate(campaign["mechanics"]):
            path = f"campaigns[{i}].mechanics[{j}]"
            first = contents.setdefault(_benefit_content(benefit), j)
            title = " ".join(benefit["title"].casefold().split())
            if title.endswith(("...", "…")):
                report("warning", "Q327", path + ".title", "权益标题疑似截断，请回查同场完整条款")
            same_title = titles.setdefault(title, j)
            if first != j:
                report("error", "Q324", path, f"与本场权益 [{first}] 内容完全相同，请合并证据")
            elif same_title != j:
                report("warning", "Q324", path + ".title",
                       f"与本场权益 [{same_title}] 标题相同，内容不同，请复核是否独立")


def _item_ids(value):
    if isinstance(value, list):
        for row in value:
            yield from _item_ids(row)
    elif isinstance(value, dict):
        if "item_id" in value:
            yield value["item_id"]
        for child in value.values():
            yield from _item_ids(child)


def _decisions(data, targets, report):
    ids = {key: set(_item_ids(row)) for key, row in targets.items()}
    for i, choice in enumerate(data["decisions"]):
        path = f"decisions[{i}]"
        target = choice["target_id"]
        if target not in targets:
            report("error", "Q213", path + ".target_id", f"找不到活动或新品 {target}")
            continue
        if "item_id" in choice and choice["item_id"] not in ids[target]:
            report("error", "Q213", path + ".item_id", f"{target} 未列出该商品")
        value = targets[target]
        field = choice["field"]
        try:
            for key in re.sub(r"\[(\d+)\]", r".\1", field).split("."):
                if isinstance(value, list) and key.isdecimal():
                    value = value[int(key)]
                elif isinstance(value, dict):
                    value = value[key]
                else:
                    raise KeyError
        except (KeyError, IndexError, ValueError):
            report("error", "Q213", path + ".field", f"在 {target} 中找不到 {field}")


def _coverage(data, campaigns, report):
    coverage = data["coverage"]
    wb = coverage["wayback"]
    for i, gap in enumerate(wb["gaps"]):
        path = f"coverage.wayback.gaps[{i}]"
        if "campaign_id" in gap and gap["campaign_id"] not in campaigns:
            report("error", "Q224", path + ".campaign_id", "官网缺口引用的活动不存在")
        if gap["start"] > gap["end"]:
            report("error", "Q202", path, "官网缺口开始日晚于结束日")
    if (wb["status"] == "unavailable" and not data["emails"]
            and coverage["milled"]["status"] not in ("complete", "no_matches")):
        report("error", "coverage", "coverage", "两源均无可核实的结果，保存进度，暂缓正式交付")


def validate(data, *, root=None, depth=None):
    """Return machine findings only. An empty list does not certify primary evidence."""
    findings = []

    def report(level, rule, path, message):
        findings.append(Finding(level, rule, path, message))

    for error in _validator().iter_errors(data):
        report("error", "schema", error.json_path, error.message[:500])
    if findings:
        return findings  # Remaining checks rely on the schema's shape and date formats.

    _check_report_text(data, report)
    seen = {}
    for key in ("campaigns", "new_releases", "evidence", "emails"):
        _index(data[key], "id", key, "Q175", report, seen)
    campaigns = {c["id"]: c for c in data["campaigns"]}
    releases = {r["id"]: r for r in data["new_releases"]}
    evidence = {e["id"]: e for e in data["evidence"]}
    _links(data, campaigns, releases, report)
    _references(data, evidence, "", report)
    if data["metadata"]["schema_version"] == "0.7.0-draft":
        _check_benefits(data["campaigns"], report)
    _decisions(data, campaigns | releases, report)
    check_dates(data, campaigns, report)
    check_products(data, evidence, root, report)
    _coverage(data, campaigns, report)
    try:
        ZoneInfo(data["metadata"]["timezone"])
    except (ValueError, ZoneInfoNotFoundError):
        report("error", "Q219", "metadata.timezone", "无法识别市场时区，请核对 IANA 名称与时区数据库")
    else:
        check_mail(data, report, root=root, depth=depth)
    return findings


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="result.json 所在路径，截图相对此文件解析")
    cli.add_argument("--depth", choices=["standard", "deep"], help="按实际调研深度检查邮件截图")
    cli.add_argument("--json", action="store_true", help="输出机器可读的核对清单")
    args = cli.parse_args()
    try:
        raw = args.input.read_text(encoding="utf-8-sig")
        data = json.loads(raw, object_pairs_hook=_object, parse_constant=_invalid_number, parse_float=Decimal)
    except (ValueError, RecursionError) as exc:
        findings = [Finding("error", "json", "$", str(exc))]
    except OSError as exc:
        cli.error(str(exc))
    else:
        try:
            findings = validate(data, root=args.input.parent, depth=args.depth)
        except (OSError, RuntimeError) as exc:
            cli.error(str(exc))

    counts = Counter(f.level for f in findings)
    if args.json:
        print(json.dumps({"errors": counts["error"], "warnings": counts["warning"],
                          "skipped": counts["skip"], "findings": [asdict(f) for f in findings]},
                         ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item.level.upper()} {item.rule} {item.path}  {item.message}")
        print(f"自动检查完成。错误 {counts['error']}，警告 {counts['warning']}，跳过 {counts['skip']}。"
              "原文、商品身份和证据取舍仍需复核。")
    return 1 if counts["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
