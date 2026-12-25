"""Q329 · 从本地 Milled 列表安排核验顺序，不联网、不写入采集结果。"""

import argparse
from collections import defaultdict
import csv
from datetime import date
import json
from pathlib import Path
from urllib.parse import urlsplit

from check_mail import detail_key


REVIEWED = {"已采集并关联", "已采集未关联", "已核实独立发送", "已收录", "已排除", "已核实重复",
            "排除加拿大", "排除窗口外未关联"}  # 兼容 P08 的两种具体排除原因
DEFERRED = {"待重试", "详情受限"}
PENDING = {"待核实详情", "市场待核实", "待比对"} | DEFERRED


def read_index(stream):
    """序号从第一条数据开始。保留原题，缺失的列表日期和标题不参与猜测。"""
    rows = csv.DictReader(stream, strict=True)
    fields = rows.fieldnames or []
    market = "目标市场" if "目标市场" in fields else "档案标签"
    required = {"品牌", market, "Milled 档案", "列表显示日期", "标题", "Milled 链接"}
    if len(set(fields)) != len(fields) or not required.issubset(fields):
        raise ValueError("请核对索引列名，缺列或重名。需要 " + "、".join(sorted(required)))
    for number, row in enumerate(rows, 1):
        if None in row or None in row.values():
            raise ValueError(f"第 {number} 条的列数与表头不符")
        brand, target, archive = (row[k].strip() for k in ("品牌", market, "Milled 档案"))
        if not all((brand, target, archive)):
            raise ValueError(f"第 {number} 条缺少品牌、市场或来源档案")
        day, subject = row["列表显示日期"].strip(), row["标题"]
        if day:
            try:
                if date.fromisoformat(day).isoformat() != day:
                    raise ValueError
            except ValueError:
                raise ValueError(f"第 {number} 条的列表日期应为 YYYY-MM-DD 或留空") from None
        status = row.get("核验结果", "").strip() or "待核实详情"
        if status not in REVIEWED | PENDING:
            raise ValueError(f"第 {number} 条的核验结果未知，请先核对断点")
        url = row["Milled 链接"].strip()
        if url:
            parts = urlsplit(url)
            host = parts.netloc.lower().removesuffix(":443")
            if (parts.scheme != "https" or host not in {"milled.com", "www.milled.com"}
                    or len(parts.path.strip("/").split("/")) < 2):
                raise ValueError(f"第 {number} 条请填写 Milled 详情页链接，未知时留空")
        # 缺字段时仅让这一行自成一组。不同市场的任务绝不共享判断。
        key = (brand, target, day, subject, None if day and subject.strip() else number)
        yield key, dict(row=number, archive=archive, url=url or None, status=status,
                        milled_id=row.get("Milled ID", "").strip() or None)


def available(item):
    return item["status"] not in DEFERRED and bool(item["url"])


def compare_sources(sources, reviewed):
    """只给直接同 ID 或同详情页的行提示，不传递合并。跨组优先复用已有证据。"""
    matches = defaultdict(set)
    checks = set()
    for rows in sources.values():
        if len(rows) < 2:
            continue
        handled = [m["row"] for m in rows if m["row"] in reviewed]
        independent = [m["row"] for m in rows if m["row"] in reviewed and m["status"] != "已核实重复"]
        if len(independent) > 1:
            # 即使组内已无待核行，也不能忽略同一详情被多次收录或既收录又排除。
            checks.add(tuple(independent))
        refs = independent or handled[:1] or [m["row"] for m in rows if available(m)][:1]
        for item in rows:
            number = item["row"]
            if refs and number not in reviewed and number not in refs:
                matches[number].update(refs)
    return matches, [list(rows) for rows in sorted(checks)]


def plan(stream):
    """分组前读取所有状态，跨组比对只在同一品牌与目标市场内进行。"""
    grouped = defaultdict(list)
    sources = defaultdict(list)
    reviewed = set()
    for key, item in read_index(stream):
        grouped[key].append(item)
        if item["status"] in REVIEWED:
            reviewed.add(item["row"])
        if item["milled_id"]:
            sources[key[:2], "id", item["milled_id"]].append(item)
        if item["url"]:
            sources[key[:2], "url", detail_key(item["url"])].append(item)
    matches, checks = compare_sources(sources, reviewed)

    def priority(item):
        number = item["row"]
        if number in reviewed:
            return 0
        if not reviewed.isdisjoint(matches.get(number, ())):
            return 1
        return 2 if available(item) else 3

    groups = []
    history = pending = 0
    for (brand, market, day, subject, _), members in grouped.items():
        count = sum(m["row"] not in reviewed for m in members)
        if not count:
            continue
        pending += count
        members.sort(key=priority)
        first = members[0]
        if first["row"] in reviewed:
            history += 1
        for item in members:
            if refs := matches.get(item["row"]):
                item["compare_with"] = sorted(refs)
        if first["row"] in reviewed or "compare_with" in first:
            action = "compare"
        elif available(first):
            action = "inspect"
        else:
            action = "defer"
        groups.append(dict(brand=brand, market=market, listed_date=day or None, subject=subject,
                           first_action=action, representative=first["row"], members=members))
    summary = dict(index_rows=len(reviewed) + pending, reviewed_rows=len(reviewed), pending_rows=pending,
                   total_groups=len(grouped), pending_groups=len(groups), with_history=history,
                   without_history=len(groups) - history)
    return {"summary": summary, "history_checks": checks, "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, help="本地 UTF-8 CSV 索引，支持 P08 表头")
    parser.add_argument("-o", "--output", type=Path, help="新建计划 JSON，省略时输出到终端")
    args = parser.parse_args()
    try:
        with args.index.open(encoding="utf-8-sig", newline="") as source:
            result = plan(source)
        if args.output:
            with args.output.open("x", encoding="utf-8") as target:
                json.dump(result, target, ensure_ascii=False, indent=2)
                target.write("\n")
            print(json.dumps(result["summary"]))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
