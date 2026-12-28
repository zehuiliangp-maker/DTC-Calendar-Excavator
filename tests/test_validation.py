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
EXAMPLES = ROOT / "examples"
sys.path.insert(0, str(SCRIPTS))
from validate import validate
sys.path.pop(0)


def point(day, basis="explicit", evidence="E001"):
    return {"date": day, "basis": basis, "evidence_id": evidence}


UNKNOWN = point(None, "unknown", None)


def reviews(*models):
    return [dict(phase=phase, product_ids=list(models), status="unknown",
                 summary="No usable captures.", evidence_ids=[])
            for phase in ("pre_launch", "launch_offers", "regular_sales")]


def campaign(cid, name, parent=None):
    row = dict(id=cid, level="L1", parent_id=parent, name=name, name_source="official_title",
               name_evidence_id="E001", start=point("2026-01-01"), end=point("2026-01-10"),
               max_discount=None, sections=[], offers=[], mechanics=[], new_release_ids=[])
    if parent:
        row.update(level="L2", type="flash_sale")
    return row


def calendar_data(*campaigns):
    sources = {"E001": "campaign_terms", "E002": "campaign_page", "E003": "homepage_banner"}
    return dict(
        metadata=dict(schema_version="0.9.0-draft", rules_revision="Q1-Q331", is_example=True,
                      brand="Sample", market="US", currency="USD", timezone="America/Los_Angeles",
                      period=dict(start="2026-01-01", end="2026-01-31")),
        campaigns=list(campaigns), new_releases=[], decisions=[],
        evidence=[dict(id=key, type=kind, url="https://example.org/sale", snapshot_url=None,
                       captured_at="2026-01-02T12:00:00Z", excerpt="Winter Sale")
                  for key, kind in sources.items()],
        coverage=dict(wayback=dict(status="complete", gaps=[])))


class BenefitTests(unittest.TestCase):
    def setUp(self):
        self.period = dict(period_type="redemption", start=point("2026-01-08"), end=point("2026-01-15"))
        self.benefit = dict(type="sample_pack", group="purchase", title="Free sample pack",
                            evidence_ids=["E001"], periods=[self.period])
        self.terms = dict(conditions=["One code per order."], evidence_ids=["E001"], periods=[])
        self.price = dict(item_id="P001", price=10, evidence_ids=["E001"])
        self.campaign = campaign("C01", "Winter Sale")
        self.campaign["mechanics"] = [self.benefit]
        self.data = calendar_data(self.campaign)

    def assertInvalidShape(self):
        self.assertEqual({f.rule for f in validate(self.data)}, {"schema"})

    def test_legacy_files_and_mixed_benefits_require_migration(self):
        self.assertEqual(validate(self.data), [])
        for version in ("0.6.0-draft", "0.7.0-draft", "0.8.0-draft"):
            with self.subTest(version=version):
                self.data["metadata"]["schema_version"] = version
                self.assertInvalidShape()
        self.data["metadata"]["schema_version"] = "0.9.0-draft"
        legacy = dict(type="gift", reward="One free sample", evidence_id="E001", periods=[self.period])
        self.data["campaigns"].append(dict(self.campaign, id="C02", mechanics=[legacy]))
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


def cross_record_data():
    """Fresh records for tests that mutate campaigns, layouts and evidence."""
    names = {"P001": "Bag", "P002": "Hat", "P003": "Bottle", "P004": "Gloves"}

    def section(sid, *items, position=1):
        return dict(section_id=sid, type="product_list", name="Picks", position=position,
                    products=[dict(item_id=k, name=names[k], position=i) for i, k in enumerate(items, 1)])

    def offer(sid, item, price):
        return dict(item_id=item, product=names[item], section_id=sid, bundle_items=[],
                    price_type="regular_min", sale_price=price, is_from=False, evidence_id="E002")

    sale = campaign("C01", "Winter Sale")
    banner = dict(section_id="S001", type="banner", name=None, products=[], position=1, screenshot=None)
    sale.update(layout_evidence_id="E002", sections=[banner, section("S002", "P001", "P002", "P003", position=2)],
                supplemental_layouts=[dict(layout_evidence_id="E002", sections=[section("S003", "P001")])],
                offers=[offer("S003", "P001", 30), offer("S002", "P002", 20)])

    gifts = campaign("C02", "Gifts")
    period = dict(period_type="participation", start=point("2026-01-02"), end=point("2026-01-09"))
    gifts["coupon_terms"] = dict(conditions=["One code per order."], evidence_ids=["E001"], periods=[period])
    gifts["mechanics"] = [dict(type="tiered_gift", title="Free gifts", group="purchase", periods=[],
                               evidence_ids=["E001"], tiers=[dict(op="gte", threshold=50, reward="A scarf")])]

    main = campaign("C03", "Outdoor Sale")
    main.update(layout_evidence_id="E002", sections=[section("S004", "P003")],
                supplemental_layouts=[dict(layout_evidence_id="E002", sections=[section("S005", "P004")])],
                offers=[offer("S004", "P003", 25), offer("S005", "P004", 15)])
    main["mechanics"] = [dict(type="gift", group="purchase", title="Free gift",
                              evidence_ids=["E001"], periods=[deepcopy(period)])]
    flash = campaign("C04", "Flash Sale", parent="C03")
    flash["offers"] = [dict(offer("S004", "P003", price), price_type="flash", round_id=None)
                       for price in (16, 18)]

    data = calendar_data(sale, gifts, main, flash, campaign("C05", "Weekend Flash", parent="C03"))
    data["decisions"] = [dict(target_id="C01", field="offers[0].sale_price", rule_ids=["Q55"],
                              selected_evidence_ids=["E002"], alternatives=[], reason="Lowest listed price.")]
    gap = dict(start="2026-01-15", end="2026-01-16", reason="no_capture", note="No capture.")
    data["coverage"]["wayback"] = dict(status="partial", gaps=[gap])
    return data


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = cross_record_data()
        self.c = {c["id"]: c for c in self.data["campaigns"]}

    def check(self, rule, level="error"):
        findings = validate(self.data)
        self.assertIn((level, rule), [(f.level, f.rule) for f in findings], findings)

    def test_real_samples_are_unchanged_and_keep_unknown_rounds(self):
        for brand, warnings, skips in (("jackery", 0, 0), ("ecoflow", 3, 6), ("bluetti", 0, 21)):
            with self.subTest(brand=brand):
                source = EXAMPLES / f"{brand}-us-2026-07_11/result.json"
                original = source.read_bytes()
                data = json.loads(original)
                findings = validate(data, root=source.parent)
                self.assertEqual(data, json.loads(original))
                self.assertEqual(source.read_bytes(), original)
                self.assertCountEqual([(f.level, f.rule) for f in findings],
                                      [("warning", "Q209")] * warnings + [("skip", "Q210")] * skips)

    def test_report_text_reports_each_path_without_changing_data(self):
        self.data["metadata"]["market"] = "美国"
        self.c["C04"]["name"] = "新年闪购"
        self.c["C04"]["mechanics"].append(dict(type="gift", title="赠品", group="purchase",
                                               evidence_ids=["E001"], periods=[],
                                               eligibility="限会员", action="加入购物车",
                                               reward="获得积分", conditions=["会员专享"]))
        self.c["C02"]["coupon_terms"]["conditions"][0] = "不可叠加"
        self.c["C02"]["coupon_terms"]["periods"][0]["label"] = "折扣码"
        self.c["C03"]["mechanics"][0]["periods"][0]["label"] = "配件券"
        self.c["C02"]["mechanics"][0]["tiers"][0].update(reward="免费赠品", conditions=["每单一件"])
        self.c["C01"]["supplemental_layouts"][0]["sections"][0]["products"][0]["name"] = "电池"
        self.c["C01"]["offers"][0]["conditions"] = ["不含运费"]
        offer = dict(self.c["C04"]["offers"][0], conditions=["每人限购两件"])
        self.c["C03"]["mechanics"].append(dict(
            type="daily_flash_sale", title="Daily Flash Sale", group="highlights", evidence_ids=["E001"], periods=[],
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
            "campaigns[1].mechanics[0].tiers[0].reward", "campaigns[1].mechanics[0].tiers[0].conditions[0]",
            "campaigns[0].supplemental_layouts[0].sections[0].products[0].name",
            "campaigns[0].offers[0].conditions[0]",
            "campaigns[2].mechanics[1].daily_offers[0].offers[0].conditions[0]",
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

    def test_report_text_checks_models_even_when_only_referenced_by_phase_review(self):
        stage = dict(type="pre_order", name="预售", product_ids=["P001"],
                     start=point("2026-01-07"), end=UNKNOWN)
        self.data["new_releases"].append(dict(
            id="R1", name="新品", name_source="official_title", series="系列",
            products=[{"id": "P000", "name": "未关联型号"}, {"id": "P001", "name": "型号"}],
            stages=[stage], campaign_ids=[], observations=[], phase_reviews=reviews("P000", "P001"),
            start=point("2026-01-07", "calculated"), end=UNKNOWN, evidence_id="E001"))
        self.assertCountEqual([f.path for f in validate(self.data) if f.level == "error"], [
            "new_releases[0].name", "new_releases[0].products[0].name", "new_releases[0].products[1].name",
            "new_releases[0].stages[0].name",
        ])

    def test_only_website_fields_are_accepted(self):
        for obj, field, value in (
            (self.data, "emails", []),
            (self.data["coverage"], "milled", {"status": "not_run", "gaps": []}),
            (self.c["C01"], "email_ids", []),
            (self.data["evidence"][0], "milled_url", None),
        ):
            with self.subTest(field=field):
                obj[field] = value
                self.check("schema")
                del obj[field]
        del self.data["coverage"]["wayback"]
        self.check("schema")

    def test_archive_links_cannot_replace_official_sources(self):
        source = self.data["evidence"][0]
        for field, url in (
            ("url", "https://milled.com/brand"),
            ("url", "https://WWW.MILLED.com.:443/brand"),
            ("snapshot_url", "https://web.archive.org/web/20260102id_/https://us.milled.com/brand"),
            ("snapshot_url", "https://web.archive.org/web/20260102/https%3A%2F%2Fmilled.com%2Fbrand"),
            ("snapshot_url", "https://web.archive.org/web/20260102/milled.com/brand"),
        ):
            with self.subTest(url=url):
                previous = source[field]
                source[field] = url
                self.assertEqual([(f.rule, f.path) for f in validate(self.data) if f.level == "error"],
                                 [("Q330", f"evidence[0].{field}")])
                source[field] = previous
        source["url"] = "https://freshmilled.com/products"
        source["snapshot_url"] = "https://web.archive.org/web/20260102/https://example.org/milled.com"
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])
        self.c["C01"]["sections"][1]["products"][0]["url"] = "https://milled.com/search"
        self.check("Q330")

    def test_website_banner_file_is_checked_in_the_delivery_directory(self):
        banner = self.c["C01"]["sections"][0]
        banner["screenshot"] = "banner.png"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn("Q214", [f.rule for f in validate(self.data, root=root)])
            (root / "banner.png").touch()
            self.assertFalse([f for f in validate(self.data, root=root) if f.level == "error"])
        banner["screenshot"] = "../banner.png"
        self.check("Q214")

    def test_market_timezone_must_be_known(self):
        self.data["metadata"]["timezone"] = "Unknown/Zone"
        self.check("Q44")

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
        self.c["C01"]["supplemental_layouts"][0]["sections"][0]["section_id"] = "S004"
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
        offers = self.c["C04"]["offers"]
        offers[0].update(round_id="F01", conditions=["A", "B"])
        offers[1].update(round_id="F01", conditions=["B", "A"])
        self.check("Q209")
        offers[1]["round_id"] = "F02"
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])

    def test_wrong_price_location_and_order(self):
        # S002 also lists P003, but belongs to an unrelated campaign.
        self.c["C04"]["offers"][0]["section_id"] = "S002"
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
        mechanic = dict(type="daily_flash_sale", title="Daily Flash Sale", group="highlights", evidence_ids=["E001"],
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
                       observations=[], phase_reviews=reviews("P001"),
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
        # P003 is on the main layout, P004 only on the supplemental layout for C03.
        prices = [dict(item_id=item, price=0, evidence_ids=["E002"]) for item in ("P003", "P004")]
        self.c["C03"]["bulk_prices"] = prices
        self.c["C04"]["bulk_prices"] = deepcopy(prices)
        self.assertFalse([f for f in validate(self.data) if f.level == "error"])
        prices.append(dict(prices[0], price=100))
        self.c["C04"]["bulk_prices"].append(dict(prices[0], item_id="P001"))  # Only on C01.
        self.assertCountEqual([f.path for f in validate(self.data) if f.rule == "Q326"], [
            "campaigns[2].bulk_prices[2].item_id", "campaigns[3].bulk_prices[2].item_id",
        ])
        prices[0]["evidence_ids"] = ["E003"]  # Homepage banner.
        self.check("Q215")

    def test_source_failure_is_distinct_from_no_matches(self):
        for key in ("campaigns", "new_releases", "evidence", "decisions"):
            self.data[key] = []
        self.data["coverage"]["wayback"] = {"status": "unavailable", "gaps": [
            {"start": "2026-01-01", "end": "2026-01-31", "reason": "index_error", "note": "timeout"}
        ]}
        self.check("coverage")
        self.data["coverage"]["wayback"] = {"status": "complete", "gaps": []}
        self.assertEqual(validate(self.data), [])

    def test_cli_does_not_modify_input_and_rejects_duplicate_keys(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.json"
            example = EXAMPLES / "ecoflow-us-2026-07_11/result.json"
            for value, code in ((example.read_bytes(), 0), (b'{"x":1,"x":2}', 1), (b'{"x": NaN}', 1)):
                source.write_bytes(value)
                result = subprocess.run([sys.executable, "-B", SCRIPTS / "validate.py", source, "--json"],
                                        cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(json.loads(result.stdout)["errors"], code)
                self.assertEqual(source.read_bytes(), value)
