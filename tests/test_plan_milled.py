"""Offline scheduling tests. No browser session or archived mail is needed."""

import csv
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/marketing-calendar/scripts"
sys.path.insert(0, str(SCRIPTS))
from plan_milled import plan
sys.path.pop(0)


def index(*rows, market="目标市场"):
    stream = StringIO()
    fields = ["品牌", market, "Milled 档案", "列表显示日期", "标题", "Milled 链接", "核验结果", "Milled ID"]
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for i, changes in enumerate(rows, 1):
        row = dict(zip(fields, ["Sample", "US", f"store{i}", "2026-09-02", "🚀 Sale!",
                                f"https://milled.com/store{i}/promo", "", ""]))
        writer.writerow({**row, **changes})
    stream.seek(0)
    return stream


class PlanTests(unittest.TestCase):
    def test_compare_before_fetch_and_keep_every_uncertain_row(self):
        source = index({}, {"核验结果": "已采集并关联"}, {},
                       {"标题": "B", "核验结果": "排除加拿大"}, {"标题": "B"},
                       {"标题": "C", "核验结果": "已采集未关联"},
                       {"标题": "D"}, {"标题": "D"})
        result = plan(source)
        self.assertEqual(result["summary"], dict(index_rows=8, reviewed_rows=3, pending_rows=5,
                         total_groups=4, pending_groups=3, with_history=2, without_history=1))
        groups = result["groups"]
        self.assertEqual([g["representative"] for g in groups], [2, 4, 7])
        self.assertEqual([g["first_action"] for g in groups], ["compare", "compare", "inspect"])
        self.assertEqual([[m["row"] for m in g["members"]] for g in groups],
                         [[2, 1, 3], [4, 5], [7, 8]])
        self.assertTrue(all("compare_with" not in m for g in groups for m in g["members"]))

    def test_exact_keys_preserve_raw_subject_and_scope(self):
        rows = [{}, {}, {"品牌": "Other"}, {"目标市场": "CA"}, {"列表显示日期": "2026-09-03"},
                {"标题": "🚀 sale!"}, {"标题": "🚀 Sale"}, {"标题": "Sale!"}, {"标题": "🚀 Sale! "},
                {"标题": ""}, {"标题": ""}, {"列表显示日期": ""}, {"列表显示日期": ""}]
        groups = plan(index(*rows))["groups"]
        self.assertEqual([len(g["members"]) for g in groups], [2] + [1] * 11)
        self.assertEqual(groups[7]["subject"], "🚀 Sale! ")

    def test_representative_failure_and_no_usable_entry(self):
        source = index({"核验结果": "详情受限"}, {"Milled 链接": ""}, {},
                       {"标题": "B", "核验结果": "待重试"}, {"标题": "B", "Milled 链接": ""})
        first, second = plan(source)["groups"]
        self.assertEqual((first["first_action"], first["representative"]), ("inspect", 3))
        self.assertEqual({m["row"] for m in first["members"]}, {1, 2, 3})
        self.assertEqual(second["first_action"], "defer")
        self.assertEqual(len(second["members"]), 2)

    def test_identity_hints_cross_groups_but_never_brand_or_market(self):
        a = {"Milled ID": "actual-id", "Milled 链接": "https://milled.com/source/msg?id=11"}
        source = index({**a, "标题": "New day"}, {**a, "品牌": "Other"}, {**a, "目标市场": "CA"},
                       {"Milled ID": "actual-id"}, {"Milled 链接": "https://MILLED.com:443/source/msg/"
                        "?utm_campaign=test&id=11&view=expanded#body"},
                       {"Milled 链接": "https://milled.com/source/msg?id=12"},
                       {**a, "标题": "Already checked", "核验结果": "已收录"})
        result = plan(source)
        self.assertEqual(result["summary"]["pending_rows"], 6)
        rows = {m["row"]: m for g in result["groups"] for m in g["members"]}
        self.assertEqual({k: m["compare_with"] for k, m in rows.items() if "compare_with" in m},
                         {1: [7], 4: [7], 5: [7]})
        self.assertEqual(result["groups"][0]["first_action"], "compare")

    def test_repeat_link_does_not_mark_any_candidate_as_processed(self):
        link = {"Milled 链接": "https://milled.com/test/promo?id=1"}
        result = plan(index(link, link, {"Milled 链接": ""}, {"Milled 链接": ""}))
        self.assertEqual(result["summary"]["pending_rows"], 4)
        self.assertEqual(result["summary"]["reviewed_rows"], 0)
        self.assertEqual([m.get("compare_with") for m in result["groups"][0]["members"]],
                         [None, [1], None, None])

    def test_resume_from_updated_status(self):
        self.assertEqual(plan(index({}, {}))["groups"][0]["first_action"], "inspect")
        done = {"核验结果": "已采集未关联"}
        self.assertEqual(plan(index(done, {}))["groups"][0]["first_action"], "compare")
        self.assertFalse(plan(index(done, {"核验结果": "已核实重复"}))["groups"])
        self.assertEqual(plan(index(done, {"核验结果": "已核实重复"}, {}))["summary"]["pending_rows"], 1)

    def test_prefer_saved_evidence_even_when_the_matching_row_has_no_url(self):
        done = {"Milled ID": "sent", "标题": "Already reviewed", "核验结果": "已收录"}
        group, = plan(index({}, {"Milled ID": "sent", "Milled 链接": ""}, done))["groups"]
        self.assertEqual((group["first_action"], group["representative"]), ("compare", 2))
        self.assertEqual(group["members"][0]["compare_with"], [3])

    def test_blocked_row_can_reference_a_later_alternate(self):
        blocked = {"Milled ID": "msg", "核验结果": "待重试"}
        other = {"Milled ID": "msg", "标题": "Alternate"}
        for data in ([blocked, other], [other, blocked]):
            groups = {g["subject"]: g for g in plan(index(*data))["groups"]}
            self.assertEqual(groups["Alternate"]["first_action"], "inspect")
            self.assertEqual(groups["🚀 Sale!"]["members"][0]["compare_with"],
                             [groups["Alternate"]["representative"]])

    def test_conflicting_history_visible_even_without_pending_work(self):
        done = {"Milled ID": "msg", "核验结果": "已收录"}
        excluded = {"Milled ID": "msg", "核验结果": "已排除"}
        duplicate = {"Milled ID": "msg", "核验结果": "已核实重复"}
        result = plan(index(done, excluded, duplicate))
        self.assertEqual(result["history_checks"], [[1, 2]])
        self.assertFalse(result["groups"])
        self.assertFalse(plan(index(done, duplicate))["history_checks"])
        later = plan(index(done, excluded, {"Milled ID": "msg"}))
        self.assertEqual(later["groups"][0]["members"][-1]["compare_with"], [1, 2])

    def test_link_and_id_hints_are_not_transitive(self):
        one = {"Milled ID": "msg", "核验结果": "已核实独立发送"}
        two = {"Milled ID": "msg", "Milled 链接": "https://milled.com/source/second"}
        three = {"Milled 链接": two["Milled 链接"]}
        group, = plan(index(one, two, three))["groups"]
        self.assertEqual(group["members"][1]["compare_with"], [1])
        self.assertEqual(group["members"][2]["compare_with"], [2])

    def test_market_column_overrides_archive_label(self):
        data = "品牌,档案标签,目标市场,Milled 档案,列表显示日期,标题,Milled 链接\n"
        data += "A,WW,US,global,2026-07-04,Sale,\nA,US,US,local,2026-07-04,Sale,\n"
        data += "A,WW,CA,global,2026-07-04,Sale,\n"
        result = plan(StringIO(data))
        self.assertEqual([(g["market"], len(g["members"])) for g in result["groups"]],
                         [("US", 2), ("CA", 1)])

    def test_reject_malformed_or_ambiguous_input(self):
        for row in [{"品牌": ""}, {"目标市场": ""}, {"Milled 档案": ""}, {"核验结果": "?"},
                    {"列表显示日期": "2026-02-30"}, {"Milled 链接": "https://milled.com/store"},
                    {"Milled 链接": "https://milled.com@other.example/store/mail"}]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                plan(index(row))
        with self.assertRaises(ValueError):
            plan(StringIO("品牌,标题\nSample,Test\n"))

    def test_cli_accepts_p08_headers_and_does_not_overwrite(self):
        with TemporaryDirectory() as directory:
            src = Path(directory) / "milled-index.csv"
            dest = Path(directory) / "plan.json"
            original = index({}, {}, market="档案标签").getvalue().encode("utf-8-sig")
            src.write_bytes(original)
            command = [sys.executable, "-B", SCRIPTS / "plan_milled.py", src]

            def run(*args):
                return subprocess.run([*command, *args], cwd=directory, capture_output=True, text=True)

            console = run()
            self.assertEqual(console.returncode, 0, console.stderr)
            expected = json.loads(console.stdout)
            self.assertEqual(expected["summary"]["pending_groups"], 1)
            self.assertEqual(json.loads(run("-o", dest).stdout), expected["summary"])
            self.assertNotEqual(run("-o", dest).returncode, 0)
            self.assertNotEqual(run("-o", src).returncode, 0)
            self.assertEqual(json.loads(dest.read_text(encoding="utf-8")), expected)
            self.assertEqual(src.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
