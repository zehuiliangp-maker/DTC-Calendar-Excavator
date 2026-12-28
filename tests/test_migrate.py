"""Offline migration must preserve official evidence and never overwrite its input."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/marketing-calendar/scripts"))
from migrate import migrate
sys.path.pop(0)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "old.json"
        self.output = self.source.with_name("new.json")
        self.data = {
            "metadata": dict(schema_version="0.7.0-draft", rules_revision="Q1-Q328",
                             is_example=True, brand="Sample", market="US", currency="USD",
                             timezone="America/Los_Angeles",
                             period=dict(start="2026-01-01", end="2026-01-31")),
            "campaigns": [], "new_releases": [], "decisions": [],
            "evidence": [dict(id="E1", type="campaign_page", url="https://example.org/sale",
                              snapshot_url=None, captured_at="2026-01-02T00:00:00Z",
                              excerpt="Subscribe by email to receive a gift.")],
            "emails": [{"subject": "discard-this"}],
            "coverage": {"wayback": dict(status="complete", gaps=[]),
                         "milled": dict(status="partial", gaps=[{"note": "discard-this"}])},
        }

    def convert(self):
        raw = json.dumps(self.data)
        self.source.write_text(raw, encoding="utf-8")
        migrate(self.source, self.output)
        self.assertEqual(self.source.read_text(encoding="utf-8"), raw)
        return json.loads(self.output.read_text(encoding="utf-8"))

    def test_only_official_data_in_new_file(self):
        converted = self.convert()
        self.data.pop("emails")
        self.data["coverage"].pop("milled")
        self.data["metadata"].update(schema_version="0.9.0-draft", rules_revision="Q1-Q331")
        self.assertEqual(converted, self.data)

    def test_legacy_benefit_preserves_citation_and_decision(self):
        self.data["metadata"]["schema_version"] = "0.6.0-draft"
        point = dict(date="2026-01-02", basis="explicit", evidence_id="E1")
        benefit = dict(type="coupon", evidence_id="E1", periods=[], reward="Free gift")
        self.data["campaigns"].append(dict(
            id="C1", level="L1", parent_id=None, name="Sale", name_source="official_title",
            name_evidence_id="E1", start=point, end=point, max_discount=None, sections=[],
            offers=[], mechanics=[benefit], new_release_ids=[]))
        self.data["decisions"].append(dict(
            target_id="C1", field="mechanics[0].evidence_id", rule_ids=["Q51"],
            selected_evidence_ids=["E1"], alternatives=[], reason="Only official source"))
        converted = self.convert()
        self.assertEqual(converted["campaigns"][0]["mechanics"], [
            dict(type="coupon", group="purchase", title="Coupon", evidence_ids=["E1"],
                 periods=[], reward="Free gift")])
        self.assertEqual(converted["decisions"][0]["field"], "mechanics[0].evidence_ids[0]")

    def test_08_release_migration_preserves_endpoints_without_inventing_review(self):
        old = json.loads((ROOT / "examples/jackery-us-2026-07_11/result.json").read_text(encoding="utf-8"))
        old["metadata"].update(schema_version="0.8.0-draft", rules_revision="Q1-Q330")
        for release in old["new_releases"]:
            del release["observations"], release["phase_reviews"]
        # Remove decisions about fields that did not exist in 0.8. Keep the original date rules.
        old["decisions"] = [d for d in old["decisions"]
                            if not d["field"].startswith(("observations", "phase_reviews"))]
        for decision in old["decisions"]:
            if "Q331" in decision["rule_ids"]:
                decision["rule_ids"].remove("Q331")
        self.data = old
        result = self.convert()
        for release in result["new_releases"]:
            self.assertEqual(release.pop("observations"), [])
            reviews = release.pop("phase_reviews")
            self.assertCountEqual([r["phase"] for r in reviews], ["pre_launch", "launch_offers", "regular_sales"])
            for item in reviews:
                self.assertEqual((item["status"], item["evidence_ids"]), ("not_checked", []))
                self.assertEqual(item["product_ids"], [p["id"] for p in release["products"]])
        result["metadata"] = old["metadata"]
        self.assertEqual(old, result)

    def test_mixed_version_does_not_overwrite_release_research(self):
        self.data["new_releases"] = [dict(observations=[{"summary": "Do not erase"}])]
        with self.assertRaisesRegex(ValueError, "旧版新品"):
            self.convert()
        self.assertFalse(self.output.exists())

    def test_rejects_existing_target_including_source(self):
        self.source.write_text(json.dumps(self.data), encoding="utf-8")
        self.output.write_text("existing", encoding="utf-8")
        for path in (self.output, self.source):
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                migrate(self.source, path)
            self.assertEqual(path.read_bytes(), before)

    def test_unrecognized_or_invalid_data_is_not_published(self):
        for key, value in (("schema_version", "0.4.0-draft"), ("currency", "??")):
            with self.subTest(key=key):
                before = self.data["metadata"][key]
                self.data["metadata"][key] = value
                with self.assertRaises(ValueError):
                    self.convert()
                self.assertFalse(self.output.exists())
                self.data["metadata"][key] = before
