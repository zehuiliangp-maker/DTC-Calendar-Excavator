"""Q331: observed facts, effective dates and missing phases are independent."""

from copy import deepcopy
from datetime import datetime
import json
import re
import unittest
from zoneinfo import ZoneInfo

from test_validation import EXAMPLES, UNKNOWN, calendar_data, point, reviews, validate


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.data = calendar_data()
        self.fact = dict(phase="regular_sales", kind="regular_sales", basis="observed",
                         product_ids=["M1"], summary="Regular orders are open.", evidence_ids=["E001"])
        self.reviews = reviews("M1")
        self.reviews[0].update(status="not_observed", summary="No teaser found in the reviewed pages.")
        self.reviews[1].update(status="confirmed_absent", summary="No launch offer per the FAQ.",
                               evidence_ids=["E002"])
        self.reviews[2].update(status="observed", summary="Ordering was available.", evidence_ids=["E001"])
        self.release = dict(id="R1", name="Direct launch", name_source="official_title", series=None,
                            products=[dict(id="M1", name="Example")], start=UNKNOWN, end=UNKNOWN,
                            observations=[self.fact], phase_reviews=self.reviews, stages=[],
                            campaign_ids=[], evidence_id="E001")
        self.data["new_releases"].append(self.release)

    def errors(self):
        return {f.rule for f in validate(self.data) if f.level == "error"}

    def test_direct_sales_requires_no_teaser_offer_campaign_or_invented_date(self):
        before = deepcopy(self.data)
        self.assertEqual([(f.rule, f.level) for f in validate(self.data)], [("Q210", "skip")])
        self.assertEqual(before, self.data)
        self.release["start"] = point("2026-01-02", "calculated")
        self.assertEqual(self.errors(), {"Q189"})
        self.release["observations"] = []
        self.assertEqual(self.errors(), {"schema"})

    def test_phase_coverage_is_per_model(self):
        self.release.update(series="Series")
        self.release["products"].append(dict(id="M2", name="Second model"))
        self.assertEqual(self.errors(), {"Q331"})
        for row in self.reviews:
            row["product_ids"].append("M2")
        self.assertFalse(self.errors())
        self.reviews.append(dict(self.reviews[2], product_ids=["M2"]))
        self.assertEqual(self.errors(), {"Q331"})

    def test_no_evidence_cannot_prove_absence(self):
        for status in ("unknown", "not_observed", "not_checked", "not_applicable"):
            self.reviews[0]["status"] = status
            self.assertFalse(self.errors())
        for status in ("confirmed_absent", "confirmed", "observed", "inferred", "not_yet_reached", "conflict"):
            self.reviews[0]["status"] = status
            self.assertEqual(self.errors(), {"schema"})
        self.reviews[0]["evidence_ids"] = ["E002", "E003"]
        self.assertFalse(self.errors())

    def test_observation_dates_are_discriminated(self):
        for basis in ("explicit", "calculated", "planned", "inferred"):
            with self.subTest(basis=basis):
                self.fact["basis"] = basis
                self.assertEqual(self.errors(), {"schema"})
                self.fact["date"] = "2026-01-02"
                self.assertFalse(self.errors())
                del self.fact["date"]
        self.fact.update(basis="observed", date="2026-01-02")
        self.assertEqual(self.errors(), {"schema"})

    def test_window_compares_instants_and_checks_candidate_in_market_time(self):
        self.data["evidence"][0]["captured_at"] = "2026-01-03T07:00:00Z"
        self.data["evidence"][1]["captured_at"] = "2026-01-02T23:55:00-08:00"
        self.fact.update(basis="inferred", evidence_ids=["E001", "E002"],
                         window=dict(from_evidence_id="E001", to_evidence_id="E002"))
        self.assertFalse(self.errors())  # Window only, without guessing a date.
        self.fact["date"] = "2026-01-02"
        self.assertFalse(self.errors())
        self.fact["date"] = "2026-01-03"
        self.assertEqual(self.errors(), {"Q331"})
        del self.fact["date"]
        self.fact["evidence_ids"] = ["E001"]
        self.assertEqual(self.errors(), {"Q331"})
        self.fact["evidence_ids"].append("E002")
        for time in ("2026-01-03T06:59:59Z", "2026-01-02T23:00:00-08:00"):
            self.data["evidence"][1]["captured_at"] = time
            self.assertEqual(self.errors(), {"Q331"})
        self.fact["basis"] = "observed"
        self.assertEqual(self.errors(), {"schema"})

    def test_bad_model_campaign_source_or_display_text(self):
        for row in (self.fact, self.reviews[2]):
            for key, value, rule in [("product_ids", ["foreign"], "Q182"),
                                     ("evidence_ids", ["missing"], "Q212"), ("summary", "缺失", "Q322")]:
                original = row[key]
                row[key] = value
                self.assertIn(rule, self.errors())
                row[key] = original
        self.fact.update(campaign_id="C7", placement="页面", audience="会员")
        self.assertEqual(self.errors(), {"Q185", "Q322"})


class FieldSamples(unittest.TestCase):
    def load_release(self, brand, rid):
        data = json.loads((EXAMPLES / f"{brand}-us-2026-07_11/result.json").read_text(encoding="utf-8"))
        self.zone = ZoneInfo(data["metadata"]["timezone"])
        self.evidence = {e["id"]: e for e in data["evidence"]}
        self.campaigns = {c["id"]: c for c in data["campaigns"]}
        self.decisions = [d for d in data["decisions"] if d["target_id"] == rid]
        r = next(r for r in data["new_releases"] if r["id"] == rid)
        self.assertTrue(all(p["status"] != "not_checked" for p in r["phase_reviews"]))
        self.facts = r["observations"]
        return r

    def captured(self, eid):
        stamp = self.evidence[eid]["captured_at"].replace("Z", "+00:00")
        return datetime.fromisoformat(stamp).astimezone(self.zone)

    def observed(self, kind):
        return {(self.captured(o["evidence_ids"][0]).date().isoformat(), tuple(o["product_ids"]))
                for o in self.facts if o["kind"] == kind and o["basis"] == "observed"}

    def windows(self, kind, model):
        def local_day(eid):
            return self.captured(eid).date().isoformat()

        return {(local_day(o["window"]["from_evidence_id"]), local_day(o["window"]["to_evidence_id"]))
                for o in self.facts if o["kind"] == kind and model in o["product_ids"] and "window" in o}

    def test_field_samples_cover_every_model_and_phase(self):
        for brand, count in (("jackery", 1), ("ecoflow", 3), ("bluetti", 5)):
            path = EXAMPLES / f"{brand}-us-2026-07_11/result.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(len(data["new_releases"]), count)
            for r in data["new_releases"]:
                with self.subTest(brand=brand, release=r["id"]):
                    self.assertTrue(r["observations"])
                    self.assertCountEqual(
                        [(mid, review["phase"]) for review in r["phase_reviews"]
                         if review["status"] != "not_checked" for mid in review["product_ids"]],
                        [(model["id"], phase) for model in r["products"]
                         for phase in ("pre_launch", "launch_offers", "regular_sales")])

    def test_homepower_early_bird_and_bundle_availability(self):
        r = self.load_release("jackery", "N01")
        bird = next(s for s in r["stages"] if s["type"] == "early_bird")
        self.assertEqual([bird[k]["date"] for k in ("start", "end")], ["2026-08-27", "2026-09-03"])
        self.assertEqual(r["phase_reviews"][0]["status"], "not_observed")
        for day in ("2026-08-28", "2026-08-30"):
            self.assertIn((day, ("R001",)), self.observed("slogan"))
        self.assertIn(("2026-09-03", "2026-09-06"), self.windows("regular_sales", "R001"))
        self.assertIn(("2026-09-13", "2026-09-19"), self.windows("regular_price", "R001"))
        self.assertFalse(any("date" in o for o in self.facts if "window" in o))
        for kind in ("in_stock", "sold_out"):
            self.assertIn(("2026-12-28", ("R001",)), self.observed(kind))

    def test_titan_timer_targets_and_blog_artwork_do_not_change_offer_terms(self):
        r = self.load_release("ecoflow", "R01")
        end = next(s["end"] for s in r["stages"] if s["type"] == "early_bird")
        self.assertEqual((end["basis"], end["date"]), ("explicit", "2026-11-02"))
        self.assertIn("11:59 PM Pacific Time", self.evidence[end["evidence_id"]]["excerpt"])
        timers = {tuple(o["product_ids"]): o for o in self.facts
                  if o["kind"] == "countdown" and o["basis"] == "calculated"}
        for ids, time in ((("R01P1",), "07:59:59"), (("R01P2", "R01P3"), "22:59:59")):
            timer = timers[ids]
            self.assertEqual((timer["phase"], timer["date"]), ("pre_launch", end["date"]))
            sources = [self.evidence[k]["excerpt"] for k in timer["evidence_ids"]
                       if "<ef-countdown" in self.evidence[k]["excerpt"]]
            self.assertGreaterEqual(len(sources), len(ids))
            for raw in sources:
                target = re.search(r'<ef-countdown data-end-date="([^"]+)"', raw)
                self.assertIsNotNone(target)
                self.assertEqual(datetime.fromisoformat(target[1]).astimezone(self.zone).isoformat(),
                                 end["date"] + "T" + time + "-08:00")
        for phase, copy, date in (("pre_launch", "Get Early-Bird Offer", "2026-10-18"),
                                  ("launch_offers", "Shop Now", "2026-11-12")):
            banner = next(o for o in self.facts if "blog sidebar" in o.get("placement", "")
                          and copy in o["summary"])
            self.assertEqual((banner["phase"], banner["basis"]), (phase, "observed"))
            image = banner["evidence_ids"][0]
            self.assertIn(copy, self.evidence[image]["excerpt"])
            self.assertEqual(self.captured(image).date().isoformat(), date)
            host = next(e for e in banner["evidence_ids"] if "/us/blog/" in self.evidence[e]["url"])
            self.assertIn("/".join(self.evidence[image]["url"].rsplit("/", 2)[-2:]), self.evidence[host]["excerpt"])
            self.assertEqual((self.captured(image) - self.captured(host)).total_seconds(), 3)

    def test_homepower_menu_and_solar_kit_do_not_date_standalone_orders(self):
        self.load_release("jackery", "N01")
        menu = next(o for o in self.facts if "window" in o and "Shop menu" in o.get("placement", ""))
        for side, labels in (("from", ("17%", "13%")), ("to", ("10%", "8%"))):
            excerpt = self.evidence[menu["window"][side + "_evidence_id"]]["excerpt"]
            self.assertIn("Shop Menu", excerpt)
            for label in labels:
                self.assertIn(label + " OFF", excerpt)
        self.assertIn(("2026-09-03", "2026-09-05"), self.windows("regular_promotion", "R001"))
        self.assertIn(("2026-09-03", "2026-09-06"), self.windows("regular_sales", "R001"))
        kit = next(o for o in self.facts if o["kind"] == "available_now" and "200W kit" in o.get("placement", ""))
        source = kit["evidence_ids"][0]
        self.assertEqual(self.captured(source).date().isoformat(), "2026-09-05")
        self.assertIn("SolarSaga 200W", self.evidence[source]["excerpt"])
        self.assertIn("Add to cart Buy it now", self.evidence[source]["excerpt"])

    def test_elite_100_banner_artwork_and_kit_status_are_separate(self):
        r = self.load_release("bluetti", "N01")
        for platform, day, delay in (("Desktop", "2026-09-03", 8), ("Mobile", "2026-09-06", 1)):
            o = next(o for o in self.facts if platform + " announcement bar" in o.get("placement", ""))
            image, host = o["evidence_ids"][:2]
            self.assertEqual((o["phase"], o["basis"]), ("launch_offers", "observed"))
            self.assertEqual(self.captured(image).date().isoformat(), day)
            self.assertEqual((self.captured(image) - self.captured(host)).total_seconds(), delay)
            self.assertIn("Buy Now", self.evidence[image]["excerpt"])
            self.assertIn(self.evidence[image]["url"].split("-")[-1], self.evidence[host]["excerpt"])
        kit = next(o for o in self.facts if o.get("audience") == "200W kit buyers" and "window" in o)
        for side, expected in (("from", "09-02 22:17:26"), ("to", "09-03 12:57:16")):
            eid = kit["window"][side + "_evidence_id"]
            self.assertEqual(self.captured(eid).strftime("%m-%d %H:%M:%S"), expected)
            self.assertIn("49212173091035", self.evidence[eid]["excerpt"])
            self.assertEqual("Pre-Order" in self.evidence[eid]["excerpt"], side == "from")
        self.assertEqual(next(s for s in r["stages"] if s["type"] == "pre_order")["end"], UNKNOWN)
        self.assertIn(("2026-09-06", ("R01",)), self.observed("regular_sales"))
        search = [o for o in self.facts if "search configuration" in o.get("placement", "")]
        self.assertEqual(len(search), 2)
        for o in search:
            self.assertEqual(o["basis"], "observed")
            self.assertIn('"variantID":"49212162277595","price":"429.00"', self.evidence[o["evidence_ids"][0]]["excerpt"])

    def test_elite_30_banner_window_does_not_date_a_launch_or_offer(self):
        r = self.load_release("bluetti", "N03")
        o = next(o for o in self.facts if o["kind"] == "announcement" and "window" in o)
        first, last = (o["window"][k + "_evidence_id"] for k in ("from", "to"))
        self.assertEqual(self.evidence[first]["url"], self.evidence[last]["url"])
        self.assertEqual(self.captured(first).strftime("%m-%d %H:%M:%S"), "10-28 13:51:07")
        self.assertEqual(self.captured(last).strftime("%m-%d %H:%M:%S"), "10-28 22:02:30")
        self.assertIn("Elite 30 mini", self.evidence[last]["excerpt"])
        self.assertIn("Shop Now", self.evidence[last]["excerpt"])
        self.assertEqual((r["start"], r["end"]), (UNKNOWN, UNKNOWN))
        self.assertFalse(any(o["kind"] in ("countdown", "early_bird", "free_gift") for o in self.facts))
        self.assertIn(("2026-12-06", ("R03",)), self.observed("regular_price"))
        self.assertIn(("2026-12-09", "2026-12-28"), self.windows("availability", "R03"))
        self.assertFalse(self.observed("regular_sales"))

    def test_pioneer_navigation_does_not_date_paid_reservation(self):
        r = self.load_release("bluetti", "N05")
        menu = next(o for o in self.facts if "12:17 a.m." in o["summary"] and o["kind"] == "slogan")
        for eid in menu["evidence_ids"][:2]:
            self.assertEqual(self.captured(eid).date().isoformat(), "2026-11-30")
            self.assertIn("Beyond Fuel. Earn More", self.evidence[eid]["excerpt"])
            self.assertIn("/pages/pioneer-5000-e-generator", self.evidence[eid]["excerpt"])
        self.assertNotIn(("2026-11-30", ("R05",)), self.observed("reservation"))
        self.assertEqual(r["end"], UNKNOWN)
        self.assertFalse(any(o["phase"] == "regular_sales" for o in self.facts))

    def test_jackery_revised_spin_terms_apply_to_entry_and_redemption(self):
        data = json.loads((EXAMPLES / "jackery-us-2026-07_11/result.json").read_text(encoding="utf-8"))
        promo = next(c for c in data["campaigns"] if c["id"] == "C26")
        decision = next(d for d in data["decisions"] if d["target_id"] == "C26"
                        and d["field"] == "mechanics[1].periods")
        draw = promo["mechanics"][1]
        self.assertIn({"value": "2026-12-06", "evidence_id": "E730"}, decision["alternatives"])
        self.assertEqual(draw["evidence_ids"], decision["selected_evidence_ids"])
        self.assertCountEqual([p["period_type"] for p in draw["periods"]], ["redemption", "participation"])
        for period in draw["periods"]:
            self.assertEqual(period["end"]["date"], "2026-11-16")
            self.assertIn(period["end"]["evidence_id"], draw["evidence_ids"])

    def test_titan_reservation_and_fulfillment_by_model(self):
        r = self.load_release("ecoflow", "R01")
        stages = {s["type"]: s for s in r["stages"]}
        self.assertEqual(stages["early_bird"]["end"]["date"], "2026-11-02")
        self.assertEqual(stages["official_launch"]["start"]["date"], "2026-11-03")
        for kind in ("registration", "reservation"):
            self.assertTrue(any(o["kind"] == kind and o.get("date") == "2026-10-13"
                                for o in self.facts))
        self.assertIn(("2026-12-28", ("R01P1",)), self.observed("pre_order"))
        self.assertIn(("2026-12-28", ("R01P2",)), self.observed("in_stock"))
        self.assertIn(("2026-12-28", ("R01P3",)), self.observed("estimated_shipping"))
        self.assertIn(("2026-11-16", "2026-11-27"), self.windows("pre_order", "R01P1"))
        self.assertFalse(self.windows("pre_order", "R01P2"))
        self.assertIn(("2026-10-14", "2026-10-16"), self.windows("cta", "R01P3"))

    def test_delta_early_bird_end_does_not_establish_regular_sales(self):
        r = self.load_release("ecoflow", "R02")
        self.assertEqual(r["phase_reviews"][0]["status"], "unknown")
        self.assertFalse(any(s["type"] == "teaser" for s in r["stages"]))
        self.assertTrue(any(o["kind"] == "registration" and o["phase"] == "launch_offers"
                            and o["campaign_id"] == "C17" and "5%" in o["summary"] for o in self.facts))
        self.assertEqual(r["end"]["basis"], "calculated")
        self.assertEqual(r["end"]["date"], "2026-12-07")
        self.assertIn(("2026-12-28", ("R02P1",)), self.observed("sold_out"))
        self.assertIn(("2026-12-28", ("R02P2",)), self.observed("pre_order"))
        self.assertFalse(self.observed("regular_sales"))

    def test_gen4_carousel_copy_belongs_to_launch_offers(self):
        cases = (
            ("R02", "delta-gen4-series", "Get Early-Bird Access", "2026-11-12"),
            ("R03", "river-gen4-series", "Smallest in Its Class. Outsized Performance.", "2026-11-24"),
        )
        for rid, series, copy, day in cases:
            with self.subTest(release=rid):
                self.load_release("ecoflow", rid)
                banner = next(o for o in self.facts if o["kind"] == "slogan"
                              and "blog carousel" in o.get("placement", "").lower())
                self.assertIn(copy, banner["summary"])
                self.assertEqual((banner["phase"], banner["basis"]), ("launch_offers", "observed"))
                image, host = banner["evidence_ids"][:2]
                self.assertIn(copy, self.evidence[image]["excerpt"])
                self.assertIn(f"/us/{series}", self.evidence[host]["excerpt"])
                self.assertEqual(self.captured(image).date().isoformat(), day)
                self.assertFalse(any(o["phase"] == "pre_launch" and image in o["evidence_ids"]
                                     for o in self.facts))

    def test_elite_shopping_banners_are_not_teaser_start_dates(self):
        for rid, model, day in (("N01", "R01", "2026-09-06"), ("N03", "R03", "2026-10-29")):
            with self.subTest(release=rid):
                r = self.load_release("bluetti", rid)
                self.assertEqual(r["start"], UNKNOWN)
                self.assertIn((day, (model,)), self.observed("slogan"))
                self.assertIn(("2026-11-19", (model,)), self.observed("regular_promotion"))
                self.assertFalse(any(s["type"] in ("teaser", "early_bird") for s in r["stages"]))

    def test_elite_100_mini_preorder_is_limited_to_solar_kit(self):
        r = self.load_release("bluetti", "N01")
        self.assertIn(("2026-09-02", ("R01",)), self.observed("available_now"))
        preorder = next(s for s in r["stages"] if s["type"] == "pre_order")
        self.assertIn("200W", preorder["name"])
        self.assertEqual((preorder["start"], preorder["end"]), (UNKNOWN, UNKNOWN))
        fact = next(o for o in self.facts if o["kind"] == "pre_order")
        self.assertIn("200W", fact["audience"])
        self.assertIn("200W $ 649.00 Pre-Order", self.evidence[fact["evidence_ids"][0]]["excerpt"])

    def test_elite_30_mini_stock_and_card_scope(self):
        r = self.load_release("bluetti", "N03")
        self.assertIn(("2026-10-29", ("R03",)), self.observed("estimated_shipping"))
        self.assertIn(("2026-12-08", ("R03",)), self.observed("regular_price"))
        self.assertIn(("2026-12-09", ("R03",)), self.observed("out_of_stock"))
        self.assertIn(("2026-12-08", "2026-12-09"), self.windows("out_of_stock", "R03"))
        self.assertFalse(any(o["kind"] in ("launch_gift", "free_gift") for o in self.facts))
        self.assertEqual(r["campaign_ids"], [])

    def test_elite_200_mini_signup_deadline_and_regular_price(self):
        r = self.load_release("bluetti", "N04")
        self.assertEqual(r["start"], UNKNOWN)
        for kind in ("early_pricing_information", "launch_notification"):
            self.assertIn(("2026-12-02", ("R04",)), self.observed(kind))
        self.assertFalse(any(o["kind"] in ("free_gift", "price_lock") for o in self.facts))
        self.assertIn(("2026-12-08", ("R04",)), self.observed("available_now"))
        self.assertIn(("2026-12-19", ("R04",)), self.observed("regular_price"))
        self.assertIn(("2026-12-10", ("R04",)), self.observed("in_stock"))
        self.assertIn(("2026-12-10", "2026-12-19"), self.windows("regular_price", "R04"))
        self.assertIn(("2026-12-14", "2026-12-17"), self.windows("regular_price", "R04"))
        self.assertCountEqual([(o["kind"], o["basis"]) for o in self.facts if o.get("date") == "2026-12-16"],
                              [("regular_price", "inferred"), ("countdown", "calculated")])
        self.assertFalse(self.observed("regular_sales"))
        self.assertTrue(any(o["kind"] == "launch_offer_ended" and o["basis"] == "explicit"
                            and o["date"] == "2026-12-15" for o in self.facts))

    def test_elite_offer_deadline_and_timer_agree_to_the_minute(self):
        r = self.load_release("bluetti", "N04")
        self.assertEqual(r["end"], UNKNOWN)
        cutoff = next(o for o in self.facts if o["kind"] == "launch_offer_ended")
        timer = next(o for o in self.facts if o["kind"] == "countdown" and o["basis"] == "calculated")
        self.assertEqual(timer["phase"], "launch_offers")
        self.assertCountEqual(timer["evidence_ids"], cutoff["evidence_ids"][:3])
        self.assertIn("11:59 p.m. PST", cutoff["summary"])
        for eid in cutoff["evidence_ids"][:3]:
            excerpt = self.evidence[eid]["excerpt"]
            self.assertIn("Ends Dec. 15 at 11:59 PM PST", excerpt)
            raw = re.search(r'"countDownEndTime"[:,](\d+)', excerpt.replace('\\"', '"'))
            self.assertIsNotNone(raw)
            self.assertEqual(datetime.fromtimestamp(int(raw[1]) / 1000, self.zone).isoformat(),
                             timer["date"] + "T00:00:00-08:00")
        self.assertTrue(any(o["kind"] == "cta" and "lottery" in o["summary"] for o in self.facts))

    def test_search_price_changes_have_separate_windows_from_storefront_prices(self):
        cases = (
            ("N02", "regular_promotion", "50933675655387", (1149, 1199), ("pages/black-friday", "products/apex-200")),
            ("N02", "regular_price", "50933675655387", (1199, 1399), ("products/apex-200",) * 2),
            ("N04", "regular_price", "51070774477019", (799, 899), ("collections/power-stations",) * 2),
        )
        for rid, kind, variant, prices, paths in cases:
            with self.subTest(release=rid, kind=kind):
                self.load_release("bluetti", rid)
                changes = [o for o in self.facts if o["kind"] == kind and "window" in o]
                search = next(o for o in changes if "search" in o.get("placement", "").lower())
                direct = next(o for o in changes if "date" in o)
                self.assertEqual(search["basis"], "inferred")
                self.assertNotIn("date", search)
                self.assertEqual(search["product_ids"], direct["product_ids"])
                for key, price, path in zip(("from_evidence_id", "to_evidence_id"), prices, paths):
                    excerpt = self.evidence[search["window"][key]]["excerpt"].replace('\\"', '"')
                    self.assertIn("newSearchConfigInfo", excerpt)
                    self.assertRegex(excerpt, rf'productRecommends.*"variantID"[:,]"{variant}","price"[:,]"{price}\.00"')
                    self.assertIn(path, self.evidence[direct["window"][key]]["url"])

    def test_elite_404_search_template_is_only_an_alternative(self):
        r = self.load_release("bluetti", "N04")
        i = next(i for i, o in enumerate(self.facts) if "window" in o and "search" in o.get("placement", ""))
        decision = next(d for d in self.decisions if d["field"] == f"observations[{i}].window")
        self.assertIn("404", decision["reason"])
        self.assertEqual(self.facts[i]["window"], {"from_evidence_id": "E551", "to_evidence_id": "E553"})
        self.assertIn({"value": self.evidence["E552"]["captured_at"], "evidence_id": "E552"},
                      decision["alternatives"])
        self.assertFalse(any("E552" in d["selected_evidence_ids"] for d in self.decisions))
        self.assertFalse(any("E552" in o["evidence_ids"] for o in self.facts + r["phase_reviews"]))

    def test_hidden_tags_do_not_grant_rewards_or_prove_availability(self):
        self.load_release("bluetti", "N04")
        self.assertIn("fall sale apex 200", self.evidence["E559"]["excerpt"])
        self.assertEqual([o["kind"] for o in self.facts if "E559" in o["evidence_ids"]], ["registration"])
        self.load_release("bluetti", "N02")
        for label, excluded in (("Super Early-Bird", "super_early_bird"), ("InStock", "in_stock")):
            alt = next(a for d in self.decisions for a in d["alternatives"] if a["value"] == label)
            eid = alt["evidence_id"]
            self.assertIn(label, self.evidence[eid]["excerpt"])
            self.assertFalse(any(o["kind"] in (excluded, "regular_sales") and eid in o["evidence_ids"]
                                 for o in self.facts))

    def test_pioneer_registration_is_not_a_generator_preorder(self):
        r = self.load_release("bluetti", "N05")
        self.assertEqual(r["start"]["date"], "2026-11-30")
        self.assertEqual([s["type"] for s in r["stages"]], ["teaser"])
        self.assertIn(("2026-12-28", ("R05",)), self.observed("reservation"))
        for kind in ("slogan", "launch_notification", "reservation"):
            self.assertIn(("2026-12-06", ("R05",)), self.observed(kind))
        self.assertFalse(any(o["kind"] in ("pre_order", "official_launch") for o in self.facts))
        self.assertEqual(r["campaign_ids"], [])

    def test_river_announcement_preorder_and_model_divergence(self):
        r = self.load_release("ecoflow", "R03")
        stages = {s["type"]: s for s in r["stages"]}
        self.assertEqual(r["start"]["date"], "2026-11-04")
        self.assertEqual(stages["announcement"]["start"]["basis"], "explicit")
        self.assertEqual(stages["pre_order"]["start"]["date"], "2026-11-24")
        self.assertEqual(stages["pre_order"]["end"], UNKNOWN)
        self.assertEqual(r["end"]["basis"], "calculated")
        self.assertEqual(r["end"]["date"], "2026-12-31")
        self.assertIn(("2026-11-24", ("R03P1", "R03P2")), self.observed("super_early_bird"))
        self.assertIn(("2026-12-02", ("R03P1",)), self.observed("early_bird"))
        self.assertIn(("2026-12-27", ("R03P2",)), self.observed("sold_out"))
        self.assertIn(("2026-12-08", ("R03P2",)), self.observed("launch_gift"))
        self.assertIn(("2026-12-20", ("R03P1",)), self.observed("early_bird"))
        self.assertIn(("2026-12-22", "2026-12-27"), self.windows("sold_out", "R03P2"))
        self.assertTrue(all(p["status"] == "unknown" for p in r["phase_reviews"]
                            if p["phase"] == "regular_sales"))
        self.assertTrue(any(o["kind"] == "launch_gift" and o["product_ids"] == ["R03P2"]
                            and "20W" in o["summary"] for o in self.facts))

    def test_river_banner_dates_the_series_offer_only(self):
        r = self.load_release("ecoflow", "R03")
        tiers = [s for s in r["stages"] if s["type"] == "early_bird"]
        self.assertEqual(len(tiers), 2)
        self.assertTrue(all(s["start"] == UNKNOWN for s in tiers))
        self.assertEqual(next(s for s in tiers if "SUPER" in s["name"])["end"], UNKNOWN)
        series = next(s for s in tiers if s["end"]["date"])
        campaign = self.campaigns[series["campaign_id"]]
        self.assertEqual(campaign["start"]["basis"], "inferred")
        self.assertEqual(campaign["end"], series["end"])
        self.assertEqual(series["end"]["basis"], "explicit")
        self.assertEqual(series["end"]["evidence_id"], r["end"]["evidence_id"])
        image = self.evidence[series["end"]["evidence_id"]]
        self.assertIn("Early Bird Ends Dec. 31", image["excerpt"])
        self.assertIn("20261124165708im_/", image["snapshot_url"])
        cutoff = next(o for o in self.facts if o["kind"] == "launch_offer_ended")
        self.assertEqual((cutoff["basis"], cutoff["date"], cutoff["campaign_id"]),
                         ("explicit", series["end"]["date"], campaign["id"]))
        self.assertCountEqual(cutoff["product_ids"], [p["id"] for p in r["products"]])
        primary, host_id, repeat_id = cutoff["evidence_ids"]
        self.assertEqual(primary, image["id"])
        host, repeat = self.evidence[host_id], self.evidence[repeat_id]
        self.assertIn("/us/blog/", host["url"])
        self.assertIn("/us/river-gen4-series", host["excerpt"])
        self.assertIn("/".join(image["url"].rsplit("/", 2)[-2:]), host["excerpt"])
        self.assertEqual((self.captured(primary) - self.captured(host_id)).total_seconds(), 1)
        self.assertEqual((repeat["url"], repeat["excerpt"]), (image["url"], image["excerpt"]))
        self.assertGreater(self.captured(repeat_id), self.captured(primary))
        self.assertFalse(any(o["phase"] == "pre_launch" and o["kind"] == "registration" for o in self.facts))
        self.assertEqual({tuple(o["product_ids"]) for o in self.facts if o["kind"] == "key_selling_points"
                          and o.get("date") == "2026-11-04"}, {("R03P1",), ("R03P2",)})

    def test_apex_observations_do_not_set_start_or_end(self):
        r = self.load_release("bluetti", "N02")
        self.assertEqual(r["start"], UNKNOWN)
        self.assertEqual(r["end"]["date"], "2026-11-18")
        self.assertIn("Ends Nov 18", self.evidence[r["end"]["evidence_id"]]["excerpt"])
        self.assertEqual([s["end"]["basis"] for s in r["stages"] if s["type"] == "early_bird"],
                         ["explicit", "unknown"])
        self.assertTrue(any("Start Small. Scale Big. Power More." in o["summary"] for o in self.facts))
        for kind in ("early_pricing_information", "launch_notification", "giveaway_entry"):
            self.assertIn(("2026-10-22", ("R02",)), self.observed(kind))
        self.assertFalse(any(o["kind"] in ("price_lock", "free_gift") for o in self.facts))
        self.assertEqual([o["date"] for o in self.facts if o["basis"] == "planned"], ["2026-11-04"])
        self.assertIn(("2026-11-05", ("R02",)), self.observed("official_launch"))
        self.assertIn(("2026-11-08", ("R02",)), self.observed("pre_order"))
        self.assertIn(("2026-11-30", ("R02",)), self.observed("early_bird"))
        self.assertEqual({o["date"] for o in self.facts if "window" in o and "date" in o},
                         {"2026-12-01", "2026-12-06"})
        self.assertIn(("2026-11-30", "2026-12-01"), self.windows("regular_promotion", "R02"))
        self.assertIn(("2026-12-05", "2026-12-06"), self.windows("regular_price", "R02"))
        self.assertIn(("2026-12-05", "2026-12-07"), self.windows("regular_price", "R02"))
        self.assertIn(("2026-12-07", ("R02",)), self.observed("regular_price"))
        self.assertIn(("2026-12-28", ("R02",)), self.observed("regular_price"))
        self.assertFalse(self.observed("regular_sales"))
