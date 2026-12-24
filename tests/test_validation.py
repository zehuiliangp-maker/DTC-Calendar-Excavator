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


class BenefitTests(unittest.TestCase):
    def setUp(self):
        self.period = dict(period_type="redemption", start=point("2026-01-08"), end=point("2026-01-15"))
        self.benefit = dict(type="sample_pack", group="purchase", title="Free sample pack",
                            evidence_ids=["E001"], periods=[self.period])
        self.terms = dict(conditions=["One code per order."], evidence_ids=["E001"], periods=[])
        self.price = dict(item_id="P001", price=10, evidence_ids=["E001"])
        self.campaign = dict(
            id="C01", level="L1", parent_id=None, name="Winter Sale", name_source="official_title",
            name_evidence_id="E001", start=point("2026-01-01"), end=point("2026-01-10"), max_discount=None,
            sections=[], offers=[], mechanics=[self.benefit], new_release_ids=[])
        self.data = dict(
            metadata=dict(schema_version="0.7.0-draft", rules_revision="Q1-Q327", is_example=True,
                          brand="Sample", market="US", currency="USD", timezone="America/Los_Angeles",
                          period=dict(start="2026-01-01", end="2026-01-31")),
            campaigns=[self.campaign], new_releases=[], emails=[], decisions=[],
            evidence=[dict(id=key, type="campaign_terms", url="https://example.org/sale", snapshot_url=None,
                           captured_at="2026-01-02T12:00:00Z", excerpt="Winter Sale") for key in ("E001", "E002")],
            coverage=dict(wayback=dict(status="complete", gaps=[]), milled=dict(status="not_run", gaps=[])))

    def assertInvalidShape(self):
        self.assertEqual({f.rule for f in validate(self.data)}, {"schema"})

    def test_version_selects_one_contract_for_all_campaigns(self):
        legacy = dict(type="赠品", scope="Face masks", reward="One free sample", evidence_id="E001",
                      periods=[self.period])
        self.assertEqual(validate(self.data), [])
        self.data["metadata"]["schema_version"] = "0.6.0-draft"
        self.assertInvalidShape()
        self.campaign["mechanics"] = [legacy]
        self.assertEqual(validate(self.data), [])  # Old type was hidden when scope and reward were both present.
        del legacy["scope"]
        self.assertEqual([f.rule for f in validate(self.data)], ["Q322"])
        legacy["type"] = "gift"
        for field, value in (("coupon_terms", self.terms), ("bulk_prices", [self.price])):
            self.campaign[field] = value
            self.assertInvalidShape()
            del self.campaign[field]
        self.period["label"] = "Sample"
        self.assertInvalidShape()
        del self.period["label"]
        self.data["metadata"]["schema_version"] = "0.7.0-draft"
        self.assertInvalidShape()
        self.data["campaigns"].append(dict(self.campaign, id="C02", mechanics=[self.benefit]))
        self.assertInvalidShape()

    def test_required_fields_type_and_special_mechanics(self):
        for key in ("type", "title", "group", "evidence_ids", "periods"):
            with self.subTest(missing=key):
                value = self.benefit.pop(key)
                self.assertInvalidShape()
                self.benefit[key] = value
        for changes in [
            dict(title=" "), dict(group="misc"), dict(eligibility=""), dict(action=False), dict(conditions=[{}]),
            dict(evidence_id="E001"), dict(evidence_ids=[]), dict(evidence_ids=["E001", "E001"]),
            dict(type="Flash Sale"), dict(type="gift__pack"), dict(type="gift\n"), dict(type="flash_sale"),
            dict(type="tiered_gift"), dict(type="daily_flash_sale"), dict(type="category_discount"),
        ]:
            with self.subTest(changes=changes):
                self.campaign["mechanics"] = [dict(self.benefit, **changes)]
                self.assertInvalidShape()

    def test_empty_or_incomplete_coupon_and_bulk_records(self):
        for changes in [
            dict(coupon_terms={}), dict(coupon_terms=dict(self.terms, conditions=[])),
            dict(coupon_terms=dict(self.terms, evidence_ids=["E001", "E001"])),
            dict(bulk_prices=[]), dict(bulk_prices=[dict(self.price, price=-1)]),
            dict(bulk_prices=[dict(self.price, evidence_ids=[])]),
        ]:
            with self.subTest(changes=changes):
                self.data["campaigns"] = [dict(self.campaign, **changes)]
                self.assertInvalidShape()

    def test_all_sources_are_checked_including_secondary_and_period_endpoints(self):
        self.campaign.update(coupon_terms=self.terms, bulk_prices=[self.price])
        for entry in (self.benefit, self.terms, self.price):
            entry["evidence_ids"].append("missing")
        self.period["end"]["evidence_id"] = "missing"
        self.assertCountEqual([f.path for f in validate(self.data) if f.rule == "Q212"], [
            "campaigns[0].mechanics[0].evidence_ids[1]", "campaigns[0].mechanics[0].periods[0].end.evidence_id",
            "campaigns[0].coupon_terms.evidence_ids[1]", "campaigns[0].bulk_prices[0].evidence_ids[1]",
        ])

    def test_duplicate_content_ignores_sources_within_one_campaign_only(self):
        other = deepcopy(self.benefit)
        other["evidence_ids"] = ["E002"]
        other["periods"][0]["start"]["evidence_id"] = "E002"
        self.data["campaigns"].append(dict(self.campaign, id="C02", mechanics=[other]))
        self.assertEqual(validate(self.data), [])
        self.campaign["mechanics"].append(other)
        self.assertEqual([(f.level, f.rule) for f in validate(self.data)], [("error", "Q324")])
        other["eligibility"] = "New customers only."
        before = deepcopy(self.data)
        self.assertEqual([(f.level, f.rule) for f in validate(self.data)], [("warning", "Q324")])
        self.assertEqual(self.data, before)

    def test_likely_truncated_title_prompts_source_review(self):
        for title in ("Free sample pack for…", "Free sample pack for... "):
            with self.subTest(title=title):
                self.benefit["title"] = title
                self.assertEqual([(f.level, f.rule, f.path) for f in validate(self.data)], [
                    ("warning", "Q327", "campaigns[0].mechanics[0].title"),
                ])
                self.assertEqual(self.benefit["title"], title)

    def test_labeled_windows_and_coupon_dates(self):
        self.period["label"] = "Voucher"
        self.benefit["periods"].append(dict(self.period, label="Gift card"))
        self.terms["periods"] = [dict(self.period)]
        self.campaign["coupon_terms"] = self.terms
        self.assertEqual(validate(self.data), [])  # Redemption may continue after the sale.
        self.benefit["periods"][1]["label"] = "Voucher"
        self.terms["periods"][0]["period_type"] = "participation"
        self.assertCountEqual([(f.rule, f.path) for f in validate(self.data)], [
            ("Q199", "campaigns[0].mechanics[0].periods[1]"),
            ("Q192", "campaigns[0].coupon_terms.periods[0].end"),
        ])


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

    def test_report_text_reports_each_path_without_changing_data(self):
        self.data["metadata"]["market"] = "美国"
        self.c["C04"]["name"] = "新年闪购"
        self.c["C04"]["mechanics"].append(dict(type="gift", title="赠品", group="purchase",
                                               evidence_ids=["E129"], periods=[],
                                               eligibility="限会员", action="加入购物车",
                                               reward="获得积分", conditions=["会员专享"]))
        self.c["C02"]["coupon_terms"]["conditions"][0] = "不可叠加"
        self.c["C02"]["coupon_terms"]["periods"][0]["label"] = "折扣码"
        self.c["C03"]["mechanics"][0]["periods"][0]["label"] = "配件券"
        self.c["C08"]["mechanics"][0]["tiers"][0].update(reward="免费赠品", conditions=["每单一件"])
        self.c["C01"]["supplemental_layouts"][0]["sections"][0]["products"][0]["name"] = "电池"
        self.c["C01"]["offers"][0]["conditions"] = ["不含运费"]
        offer = dict(self.c["C04"]["offers"][0], conditions=["每人限购两件"])
        self.c["C03"]["mechanics"].append(dict(
            type="daily_flash_sale", title="Daily Flash Sale", group="highlights", evidence_ids=["E129"], periods=[],
            daily_offers=[{"date": "2026-01-05", "offers": [offer]}]))
        before = deepcopy(self.data)
        errors = [f for f in validate(self.data) if f.level == "error"]
        self.assertEqual(self.data, before)
        self.assertEqual({f.rule for f in errors}, {"Q322"})
        self.assertCountEqual([f.path for f in errors], [
            "metadata.market", "campaigns[3].name", "campaigns[3].mechanics[0].title",
            "campaigns[3].mechanics[0].eligibility", "campaigns[3].mechanics[0].action",
            "campaigns[1].coupon_terms.conditions[0]", "campaigns[1].coupon_terms.periods[0].label",
            "campaigns[2].mechanics[0].periods[0].label",
            "campaigns[3].mechanics[0].reward", "campaigns[3].mechanics[0].conditions[0]",
            "campaigns[7].mechanics[0].tiers[0].reward", "campaigns[7].mechanics[0].tiers[0].conditions[0]",
            "campaigns[0].supplemental_layouts[0].sections[0].products[0].name",
            "campaigns[0].offers[0].conditions[0]",
            "campaigns[2].mechanics[9].daily_offers[0].offers[0].conditions[0]",
        ])

    def test_report_text_allows_hidden_copy_and_latin_names(self):
        self.c["C01"]["conditions"] = ["购买资格"]
        self.c["C04"]["conditions"] = ["仅限两件"]
        self.c["C01"]["sections"][0]["name"] = "空白横幅"
        self.c["C03"]["name"] = "Café · 25 µm / 20 μm / 5 Ω 🔥"
        self.data["evidence"][0]["excerpt"] = "原文"
        self.data["decisions"][0]["reason"] = "内部说明"
        self.data["coverage"]["wayback"]["gaps"][0]["note"] = "未覆盖"
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])

    def test_report_text_checks_release_and_preserves_linked_email_subject(self):
        self.data["metadata"]["rules_revision"] = "Q1-Q328"
        stage = dict(type="pre_order", name="预售", product_ids=["P001"],
                     start=point("2026-01-07"), end=UNKNOWN)
        self.data["new_releases"].append(dict(
            id="R1", name="新品", name_source="official_title", series="系列",
            products=[{"id": "P000", "name": "未关联型号"}, {"id": "P001", "name": "型号"}],
            stages=[stage], campaign_ids=[],
            start=point("2026-01-07", "calculated"), end=UNKNOWN, evidence_id="E001"))
        self.data["coverage"]["milled"] = {"status": "complete", "gaps": []}
        sent = dict(local="2026-01-07T09:00:00-08:00", original="2026-01-07T17:00:00Z",
                    original_timezone="世界时", timezone_status="confirmed")
        self.data["emails"].append(dict(
            id="M001", subject="冬日优惠", preheader="简介", sent_at=sent, cta=None, screenshot=None,
            campaign_id="C03", new_release_id=None, market_scope="single_market", collection_status="complete",
            email_type={"primary": "brand_marketing", "secondary": []}, milled_url="https://milled.example/1"))
        self.assertCountEqual([f.path for f in validate(self.data) if f.level == "error"], [
            "new_releases[0].name", "new_releases[0].products[1].name",
            "new_releases[0].stages[0].name",
        ])
        sent.update(local=None, original="2026-01-07")
        self.assertFalse([f for f in validate(self.data) if f.rule == "Q322" and f.path.startswith("emails")])

    def test_skipped_mail_does_not_block_website_research(self):
        self.data["coverage"]["milled"] = {"status": "not_run", "gaps": []}
        for depth in ("standard", "deep"):
            with self.subTest(depth=depth):
                self.assertFalse([f for f in validate(self.data, depth=depth) if f.level == "error"])

    def test_limited_history_requires_dates_and_cannot_be_reported_as_no_matches(self):
        self.data["metadata"]["rules_revision"] = "Q1-Q328"
        gap = dict(scope="archive", reason="history_limited", source_url=None,
                   start_date="2025-12-25", end_date="2026-01-10", note="History starts Jan 11.")
        coverage = self.data["coverage"]["milled"] = dict(status="partial", gaps=[gap])
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])
        coverage["status"] = "no_matches"
        self.check("schema")
        coverage.update(status="access_restricted", gaps=[])
        self.check("Q223")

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
        mechanic = dict(type="daily_flash_sale", title="Daily Flash Sale", group="highlights", evidence_ids=["E129"],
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

    def test_bulk_prices_share_item_ids_but_not_regular_price_uniqueness_or_other_layouts(self):
        # P004 is on the main layout, P085 only on the supplemental layout for C03.
        prices = [dict(item_id=item, price=0, evidence_ids=["E141"]) for item in ("P004", "P085")]
        self.c["C03"]["bulk_prices"] = prices
        self.c["C04"]["bulk_prices"] = deepcopy(prices)
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])
        prices.append(dict(prices[0], price=100))
        self.c["C04"]["bulk_prices"].append(dict(prices[0], item_id="P044"))  # Only on C01.
        self.assertCountEqual([f.path for f in validate(self.data) if f.rule == "Q326"], [
            "campaigns[2].bulk_prices[2].item_id", "campaigns[3].bulk_prices[2].item_id",
        ])
        prices[0]["evidence_ids"] = ["E052"]  # Homepage banner.
        self.check("Q215")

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
