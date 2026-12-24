"""Regression tests for the read-only schema and cross-record validator."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/marketing-calendar/scripts"
EXAMPLE = ROOT / "examples/result.json"
sys.path.insert(0, str(SCRIPTS))
from validate import validate
sys.path.pop(0)


def point(day, basis="explicit", evidence="E001"):
    return {"date": day, "basis": basis, "evidence_id": evidence}


UNKNOWN = point(None, "unknown", None)


class ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = json.loads(EXAMPLE.read_bytes())

    def setUp(self):
        self.data = deepcopy(self.example)
        self.c = {c["id"]: c for c in self.data["campaigns"]}

    def check(self, rule, level="error"):
        findings = validate(self.data, depth="standard")
        self.assertIn((level, rule), [(f.level, f.rule) for f in findings], findings)

    def test_real_sample_is_unchanged_and_keeps_unknown_rounds(self):
        findings = validate(self.data, depth="standard")
        self.assertEqual(self.data, self.example)
        self.assertEqual([f.rule for f in findings if f.level != "skip"], ["Q209", "Q209"])
        self.assertTrue(all(f.level != "error" for f in findings))

    def test_schema_before_relationships(self):
        self.c["C04"]["offers"][0].pop("round_id")
        self.check("schema")
        self.assertTrue(all(f.rule == "schema" for f in validate(self.data)))

    def test_format_validation(self):
        self.data["evidence"][0]["captured_at"] = "2026-02-31T12:01:00Z"
        self.data["metadata"]["period"]["end"] = "2026-01-32"
        self.data["evidence"][1]["url"] = "https://example.org/bad%zz"
        self.assertEqual({f.path for f in validate(self.data)},
                         {"$.evidence[0].captured_at", "$.metadata.period.end", "$.evidence[1].url"})

    def test_main_and_section_ids(self):
        self.data["evidence"][0]["id"] = "C04"
        self.c["C01"]["supplemental_layouts"][0]["sections"][0]["section_id"] = "S010"
        self.check("Q175")
        self.check("Q176")

    def test_child_parent_and_extension_cycle(self):
        self.c["C04"]["parent_id"] = "C05"
        self.c["C01"]["extension_of"] = "C02"
        self.c["C02"]["extension_of"] = "C01"
        failures = [x for x in validate(self.data) if x.rule == "Q211"]
        self.assertEqual(len(failures), 2)

    def test_unknown_endpoint_does_not_hide_an_explicit_violation(self):
        child = self.c["C04"]
        child["start"], child["end"] = point("2026-01-30"), UNKNOWN
        self.check("Q192")
        self.c["C03"]["end"]["basis"] = "inferred"
        self.check("Q192", "warning")

    def test_gap_dates_and_references(self):
        gap = self.data["coverage"]["wayback"]["gaps"][0]
        gap.update(start="2026-01-10", end="2026-01-09", campaign_id="X")
        self.check("Q202")
        self.check("Q224")

    def test_evidence_and_decision_paths(self):
        choice = self.data["decisions"][0]
        choice["field"] = "offers.999.product"
        choice["alternatives"].append({"value": "2026-01-01", "evidence_id": "missing"})
        self.check("Q212")
        self.check("Q213")

    def test_regular_price_unique_within_campaign(self):
        offers = self.c["C01"]["offers"]
        offers.append(dict(offers[0], sale_price=100))
        self.check("Q216")

    def test_same_round_error_and_distinct_rounds(self):
        offers = [o for o in self.c["C04"]["offers"] if o["item_id"] == "P004"]
        offers[0].update(round_id="F01", conditions=["A", "B"])
        offers[1].update(round_id="F01", conditions=["B", "A"])
        self.check("Q209")
        offers[1]["round_id"] = "F02"
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])

    def test_wrong_price_location_and_order(self):
        self.c["C04"]["offers"][0]["section_id"] = "S010"
        self.c["C01"]["sections"][1]["position"] = 4
        self.check("Q214")
        self.check("Q215")

    def test_duplicate_sales_combination(self):
        self.c["C01"]["offers"][1]["product"] = self.c["C01"]["offers"][0]["product"]
        self.check("Q178")

    def test_shared_day_and_duplicate_periods(self):
        a = dict(period_type="participation", start=point("2026-01-04"), end=point("2026-01-05"))
        b = dict(period_type="participation", start=point("2026-01-05"), end=point("2026-01-06"))
        self.c["C03"]["mechanics"][0]["periods"] = [a, b]
        self.check("Q199", "warning")
        b.update(a)
        self.check("Q199")

    def test_daily_offers_excluded_from_every_participation_window(self):
        c = self.c["C03"]
        period = dict(period_type="participation", start=point("2026-01-04"), end=point("2026-01-05"))
        daily = {"date": "2026-01-09", "offers": [self.c["C04"]["offers"][0]]}
        mechanic = dict(type="daily_flash_sale", evidence_id="E129",
                        daily_offers=[daily], periods=[period])
        c["mechanics"].append(mechanic)
        self.check("Q203")
        mechanic["periods"].append(dict(period, start=point("2026-01-08"), end=UNKNOWN))
        self.check("Q203", "skip")
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])
        mechanic["daily_offers"].append(dict(daily, offers=[self.c["C04"]["offers"][1]]))
        self.check("Q204")

    def test_release_extremum_and_bidirectional_links(self):
        stage = dict(type="early_bird", name=None, product_ids=["P001"], campaign_id="C04",
                     start=point("2026-01-07"), end=UNKNOWN)
        release = dict(id="R1", name="Launch", name_source="official_title", series=None,
                       products=[{"id": "P001", "name": "Item"}], stages=[stage], campaign_ids=["C04"],
                       start=point("2026-01-07", "calculated"), end=UNKNOWN, evidence_id="E001")
        self.data["new_releases"].append(release)
        self.check("Q184")
        self.c["C04"]["new_release_ids"].append("R1")
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])
        release["start"]["evidence_id"] = "E002"
        self.check("Q190")
        release["start"] = UNKNOWN
        self.check("Q191")
        stage["product_ids"] = ["invalid"]
        self.check("Q182")
        self.check("Q181", "warning")

    def test_source_failure_is_distinct_from_no_matches(self):
        for key in ("campaigns", "new_releases", "evidence", "decisions"):
            self.data[key] = []
        self.data["coverage"]["wayback"] = {"status": "unavailable", "gaps": [
            {"start": "2026-01-01", "end": "2026-01-31", "reason": "index_error", "note": "timeout"}
        ]}
        self.check("coverage")
        self.data["coverage"]["milled"] = {"status": "no_matches", "gaps": []}
        self.assertEqual(validate(self.data), [])

    def test_cli_does_not_modify_input_and_rejects_duplicate_keys(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.json"
            for value, code in ((EXAMPLE.read_bytes(), 0), (b'{"x":1,"x":2}', 1), (b'{"x": NaN}', 1)):
                source.write_bytes(value)
                result = subprocess.run([sys.executable, SCRIPTS / "validate.py", source, "--json"],
                                        cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(json.loads(result.stdout)["errors"], code)
                self.assertEqual(source.read_bytes(), value)
