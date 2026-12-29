"""离线渲染回归测试。浏览器交互测试仅在已有 Playwright 和 Chromium 时运行。"""

from base64 import b64encode
from collections import Counter
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/marketing-calendar/scripts/render.py"
EXAMPLES = {
    brand: ROOT / "examples" / f"{brand.lower()}-us-2026-07_11" / "result.json"
    for brand in ("Jackery", "EcoFlow", "BLUETTI")
}
EXAMPLE = EXAMPLES["EcoFlow"]
REPORT = EXAMPLE.with_name("report.html")
spec = importlib.util.spec_from_file_location("render", SCRIPT)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
browser_test = unittest.skipUnless(
    importlib.util.find_spec("playwright") and shutil.which("chromium"),
    "optional browser check requires Playwright and Chromium",
)


def embedded_result(html, script_id="result"):
    (payload,) = re.findall(
        rf'<script id="{script_id}" type="application/json">(.*?)</script>', html, re.DOTALL
    )
    return json.loads(payload)


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.source = EXAMPLE.read_text(encoding="utf-8")
        self.data = json.loads(self.source)
        self.template = render.TEMPLATE.read_text(encoding="utf-8")
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT), *args],
            cwd=self.folder, capture_output=True, text=True,
        )

    def test_offline_examples_are_reproducible(self):
        self.assertEqual(self.template.count(render.MARKER), 1)
        self.assertEqual(self.template.count(render.RELEASE_MARKER), 1)
        for brand, path in EXAMPLES.items():
            with self.subTest(brand=brand):
                source = path.read_text(encoding="utf-8")
                report = path.with_name("report.html").read_text(encoding="utf-8")
                self.assertNotIn(brand, self.template)
                self.assertNotIn(render.MARKER, report)
                self.assertNotIn(render.RELEASE_MARKER, report)
                self.assertEqual(render.render_html(source, self.template), report)
                self.assertEqual(embedded_result(report), json.loads(source))
                self.assertTrue(embedded_result(report, "release-view")["models"])
                self.assertNotRegex(report, r'(?i)<(?:script|img|link)\b[^>]*\b(?:src|href)\s*=')
                self.assertNotRegex(report, r'(?i)url\(\s*["\x27]?(?:https?:)?//')

    def test_footer_links_follow_release_timeline(self):
        report = render.render_html(self.source, self.template)
        (footer,) = re.findall(r'<footer\b[^>]*>(.*?)</footer>', report, re.DOTALL)
        self.assertGreater(report.index("<footer"), report.index('id="releases"'))
        text = " ".join(re.sub(r"<[^>]*>", "", footer).split())
        self.assertEqual(text, "Powered by DTC Calendar Excavator | Zehui Liang")
        self.assertEqual(re.findall(r'<a href="([^"]+)"', footer), [
            "https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator",
            "https://github.com/zehuiliangp-maker",
        ])

    def test_examples_only_fill_the_english_template(self):
        # Strip both JSON blocks, calendar columns, logo and URLs to recover the exact template.
        self.assertNotRegex(self.template, r"[\u3400-\u9fff]")
        for brand, path in EXAMPLES.items():
            with self.subTest(brand=brand):
                restored = path.with_name("report.html").read_text(encoding="utf-8")
                for name, marker in [("result", render.MARKER), ("release-view", render.RELEASE_MARKER)]:
                    payload = re.search(rf'<script id="{name}" type="application/json">\n(.*?)\n</script>',
                                        restored, re.S)
                    self.assertIsNotNone(payload)
                    restored = restored[:payload.start(1)] + marker + restored[payload.end(1):]
                logo = b64encode((render.LOGOS / f"{brand}.png").read_bytes()).decode("ascii")
                restored = restored.replace(f"data:image/png;base64,{logo}", render.LOGO_MARKER)
                restored = restored.replace("31,31,30,31,30", render.MONTH_MARKER)
                for marker, url in render.FOOTER_LINKS.items():
                    restored = restored.replace(url, marker)
                self.assertEqual(restored, self.template)

    def test_full_month_columns_preserve_original_period(self):
        for start, end, expected in [
            ("2026-01-16", "2026-01-16", "31"),
            ("2026-01-01", "2026-02-05", "31,28"),
            ("2027-12-30", "2028-03-01", "31,31,29,31"),
        ]:
            with self.subTest(start=start, end=end):
                self.data["metadata"]["period"] = {"start": start, "end": end}
                html = render.render_html(json.dumps(self.data), self.template)
                self.assertIn(f'data-month-days="{expected}"', html)
                self.assertEqual(embedded_result(html), self.data)
                self.assertNotIn("Drag to scroll", html)
                self.assertNotIn("Outside research period", html)

    @contextmanager
    def offline_page(self, width=1280):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as runner:
            browser = runner.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(reduced_motion="reduce", offline=True,
                                    viewport={"width": width, "height": 800})
            requests, errors = [], []
            page.on("request", lambda request: requests.append(request.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_content(render.render_html(json.dumps(self.data), self.template))
            page.evaluate("document.fonts.ready")
            page.set_default_timeout(4000)
            try:
                yield page
            finally:
                browser.close()
            self.assertFalse(errors)
            self.assertFalse(requests)

    def card_fixture(self):
        campaign = dict(id="C1", name="January", level="L1", start={"date": "2026-01-01"},
                        end={"date": "2026-01-31"}, mechanics=[], sections=[], offers=[])
        self.data = dict(
            metadata=dict(schema_version="0.9.0-draft", brand="Sample", market="US", currency="USD",
                          timezone="America/New_York", period=dict(start="2026-01-01", end="2026-01-31")),
            campaigns=[campaign], new_releases=[], decisions=[], evidence=[],
            coverage=dict(wayback={}),
        )
        return campaign

    def sample_release(self, rid, model, *stages):
        def point(day):
            return dict(date=day, basis="explicit" if day else "unknown",
                        evidence_id="E1" if day else None)

        rows = [dict(type=kind, name=None, start=point(start), end=point(end), product_ids=[model])
                for kind, start, end in stages]
        release = dict(id=rid, name=rid, products=[dict(id=model, name="Model " + model)],
                       start=point(None), end=point(None), stages=rows, observations=[],
                       phase_reviews=[], campaign_ids=[])
        self.data["new_releases"].append(release)
        return release

    @browser_test
    def test_independent_card_sections_and_shortcuts_reset_on_reopen(self):
        with self.offline_page(width=375) as page:
            page.locator("#month").click()
            page.locator('#month-options [role="option"]').first.click()
            campaign = page.locator('.campaign[data-id="C01"]')
            campaign.click()
            sections = page.locator("#record > details.foldout")
            self.assertEqual(sections.locator(":scope > summary").all_text_contents(),
                             ["Benefits", "Products"])
            self.assertEqual(page.locator("#record details[open]").count(), 0)
            self.assertEqual(page.locator("#panel-tools button").all_text_contents(), ["Products"])
            link = page.locator("#record > a.milled-link:last-child")
            self.assertTrue(link.is_visible())
            page.locator("#record > .benefits > summary").click()
            page.locator("#panel-tools").get_by_role("button", name="Products").click()
            summary = page.locator("#record > .products[open] > summary")
            self.assertTrue(summary.evaluate("s => s === document.activeElement"))
            self.assertEqual(page.locator("#record > details[open]").count(), 2)
            self.assertTrue(link.is_visible())
            page.locator("#close").click()
            campaign.click()
            self.assertEqual(page.locator("#record details[open]").count(), 0)

    @browser_test
    def test_grouped_benefits_and_separate_coupon_terms(self):
        campaign = self.card_fixture()

        def period(label, end):
            return dict(period_type="redemption", label=label, start={"date": None}, end={"date": end})

        def benefit(group, title, **fields):
            return dict(group=group, title=title, type="coupon", evidence_ids=["E1"],
                        conditions=["One per order."], **fields)

        campaign["mechanics"] = [
            benefit("services", "Free shipping", periods=[]),
            benefit("membership", "8% off for members", periods=[]),
            benefit("referral_subscription", "Referral code", periods=[]),
            benefit("membership", "A second member offer", periods=[]),
            benefit("highlights", "Win <rewards> & more", reward="Two prize types.",
                    eligibility="Adults only.", scope="Select items.", action="Sign in.",
                    periods=[period("Vouchers", "2026-02-28"), period("Gift cards", "2027-01-01")]),
            benefit("purchase", "Save $10", periods=[]),
        ]
        campaign["coupon_terms"] = dict(conditions=["Cannot be combined."], evidence_ids=["E2"],
                                        periods=[period("Codes", "2026-01-31")])
        with self.offline_page(width=320) as page:
            page.locator(".campaign").click()
            self.assertEqual(page.locator(".benefits h4").all_text_contents(), [
                "Campaign Highlights", "Purchase Benefits", "Member Benefits",
                "Referral & Subscription", "Service Benefits",
            ])
            items = page.locator(".benefits .mechanic")
            self.assertEqual(items.locator("summary").all_text_contents(), [
                "Win <rewards> & more", "Save $10", "8% off for members", "A second member offer",
                "Referral code", "Free shipping",
            ])
            self.assertEqual(page.locator("#record details[open]").count(), 0)
            page.locator(".benefits > summary").click()
            items.first.locator("summary").click()
            self.assertEqual(items.first.locator("p").all_text_contents(), [
                "Two prize types.", "Eligibility Adults only.", "Applies to Select items.",
                "How it works Sign in.", "Vouchers · Redeem Until Feb 28",
                "Gift cards · Redeem Until Jan 1, 2027", "One per order.",
            ])
            coupon = page.locator("#record > .coupon-terms")
            self.assertEqual(coupon.locator("summary").inner_text(), "Coupon Terms")
            coupon.locator("summary").click()
            self.assertEqual(coupon.locator("p").all_text_contents(),
                             ["Codes · Redeem Until Jan 31", "Cannot be combined."])
            self.assertTrue(page.locator("#record").evaluate("r => r.scrollWidth <= r.clientWidth"))
            page.locator("#close").click()
            page.locator(".campaign").click()
            self.assertEqual(page.locator("#record details[open]").count(), 0)

    @browser_test
    def test_bulk_prices_use_owner_or_parent_cards_and_stay_separate(self):
        campaign = self.card_fixture()
        self.data["evidence"] = [dict(id="E1", snapshot_url="https://example.org/archive")]
        campaign["sections"] = [dict(name="Main", section_id="S1", products=[
            dict(name="Main product", item_id="P1", url="https://example.org/product"),
        ])]
        campaign["supplemental_layouts"] = [dict(sections=[
            dict(name="More", section_id="S2", products=[dict(name="Supplement", item_id="P2")]),
        ])]
        campaign["offers"] = [dict(item_id="P1", section_id="S1", product="Main product",
                                   bundle_items=[], price_type="regular_min", sale_price=20,
                                   is_from=False, evidence_id="E1")]
        campaign["bulk_prices"] = [dict(item_id="P1", price=15, evidence_ids=["E1"])]
        campaign["coupon_terms"] = dict(conditions=["Limited stock."], evidence_ids=["E1"], periods=[])
        child = dict(campaign, id="C2", name="Child", parent_id="C1", level="L2", offers=[], sections=[],
                     supplemental_layouts=[dict(sections=[dict(name="Local", section_id="S3", products=[
                         dict(name="Local product", item_id="P1")])])],
                     bulk_prices=[dict(item_id="P1", price=14.5, evidence_ids=["E1"]),
                                  dict(item_id="P2", price=25, evidence_ids=["E1"])],
                     mechanics=[dict(type="shipping", title="Free shipping", group="services",
                                     reward="Standard shipping.", periods=[], evidence_ids=["E1"])])
        self.data["campaigns"].append(child)
        with self.offline_page() as page:
            page.locator(".campaign").click()
            self.assertEqual(page.locator(".benefits, .benefit-heading").count(), 0)
            self.assertEqual(page.locator(".subcampaigns .mechanic summary").inner_text(), "Free shipping")
            self.assertEqual(page.locator(".subcampaigns .coupon-terms").count(), 1)
            self.assertEqual(page.locator("#record > .coupon-terms").count(), 1)
            self.assertEqual(page.locator(".products .bulk-prices[open]").count(), 0)
            page.locator(".products > summary").click()
            page.get_by_role("button", name="Expand all").click()
            rows = page.locator(".products .bulk-price")
            self.assertEqual(rows.all_text_contents(), [
                "Main product from $15", "Local product from $14.5", "Supplement from $25",
            ])
            self.assertEqual(rows.first.get_attribute("href"), "https://example.org/product")
            self.assertEqual(rows.last.get_attribute("href"), "https://example.org/archive")
            self.assertEqual(page.locator(".products .offer").all_text_contents(), ["Main product $20"])
            self.assertEqual(page.locator(".bulk-prices[open]").count(), 2)
            page.get_by_role("button", name="Collapse all").click()
            self.assertEqual(page.locator(".products details[open]").count(), 0)
            self.assertEqual(page.locator("#record > .products[open]").count(), 1)

    def test_cross_month_prototype_uses_current_template(self):
        path = ROOT / "prototypes/campaign-timeline/index.html"
        html = path.read_text(encoding="utf-8")
        data = embedded_result(html)
        self.assertEqual(data["metadata"]["period"], {"start": "2026-01-01", "end": "2026-02-05"})
        self.assertTrue(data["metadata"]["is_example"])
        self.assertEqual(sum(c["level"] == "L1" for c in data["campaigns"]), 6)
        self.assertEqual(render.render_html(json.dumps(data, indent=2, ensure_ascii=False), self.template), html)

    @browser_test
    def test_milled_links_use_market_and_full_record_dates_offline(self):
        campaign = self.card_fixture()
        campaign.update(start={"date": "2026-01-04"}, end={"date": "2026-01-15"})
        self.data["campaigns"].append(dict(campaign, id="C2", start={"date": "2026-01-09"},
                                           end={"date": "2026-02-15"}))
        self.data["campaigns"].append(dict(campaign, id="C3", start={"date": None}, end={"date": None}))
        brand = "A&B + Café #1"
        self.data["metadata"].update(brand=brand, market="Germany")
        stage = ("official_launch", "2026-01-10", None)
        winter = self.sample_release("R1", "M1", stage)
        winter.update(start={"date": "2025-12-30"}, end={"date": "2026-02-02"})
        self.sample_release("R2", "M2", stage)
        with self.offline_page() as page:
            for selector, start, end in [
                ('.campaign[data-id="C1"]', "2026-01-04", "2026-01-15"),
                ('.campaign[data-id="C2"]', "2026-01-09", "2026-02-15"),
                ('.campaign[data-id="C3"]', "2026-01-01", "2026-01-31"),
                ('.nr-node[data-release="M1"]', "2025-12-30", "2026-02-02"),
                ('.nr-lead[data-release="M2"]', "2026-01-10", "2026-01-10"),
            ]:
                with self.subTest(selector=selector):
                    page.locator(selector).click()
                    dialog = page.locator("dialog[open]")
                    self.assertEqual(dialog.locator("details, #panel-tools button").count(), 0)
                    self.assertEqual(dialog.locator("a[href^='https://milled.com/']").count(), 1)
                    link = dialog.locator("a.milled-link:last-child")
                    self.assertTrue(link.is_visible())
                    self.assertEqual(link.inner_text(), "View Emails on Milled")
                    self.assertEqual(link.get_attribute("target"), "_blank")
                    self.assertEqual(set(link.get_attribute("rel").split()), {"noopener", "noreferrer"})
                    url = urlsplit(link.get_attribute("href"))
                    self.assertEqual((url.scheme, url.netloc, url.path), ("https", "milled.com", "/search"))
                    self.assertEqual(parse_qs(url.query), {
                        "q": [brand], "countries[]": ["de"], "dt_mode": ["range"],
                        "dt_start": [start], "dt_end": [end],
                    })
                    dialog.locator("button.close").click()

    @browser_test
    def test_only_dedicated_launch_campaigns_move_off_the_upper_axis(self):
        for brand, hidden, models in [
            ("Jackery", {"C14"}, {"R001"}),
            ("EcoFlow", {"C11", "C16", "C17", "C24"},
             {"R01P1", "R01P2", "R01P3", "R02P1", "R02P2", "R03P1", "R03P2"}),
            ("BLUETTI", {"C15"}, {"R02", "R05"}),
        ]:
            self.data = json.loads(EXAMPLES[brand].read_text(encoding="utf-8"))
            main = {c["id"] for c in self.data["campaigns"] if c["level"] == "L1"}
            with self.subTest(brand=brand), self.offline_page(width=1440) as page:
                # This includes offscreen months. Both BLUETTI Black Friday sales remain.
                campaigns = page.locator("#campaigns .campaign").evaluate_all("a => a.map(e => e.dataset.id)")
                self.assertCountEqual(campaigns, main - hidden)
                leads = page.locator("#releases .nr-lead").evaluate_all("a => a.map(e => e.dataset.release)")
                self.assertCountEqual(leads, models)
                self.assertEqual(page.locator(".stage-dot, .nr-node[data-stage=announcement]").count(), 0)
                if brand == "Jackery":
                    page.locator("#month").click()
                    page.locator('#month-options [role="option"]').nth(1).click()
                    node = page.locator(".nr-node")
                    self.assertEqual(node.get_attribute("data-start"), "2026-08-27")
                    self.assertEqual(node.get_attribute("data-end"), "2026-09-03")
                    node.click()
                    self.assertIn("18%", page.locator("#release-dialog .nr-step").inner_text())

    @browser_test
    def test_month_picker_and_drag_keep_both_calendars_aligned(self):
        with self.offline_page(width=1440) as page:
            def offsets():
                campaign, release = page.locator("#campaigns, #releases").evaluate_all(
                    "charts => charts.map(c => c.scrollLeft)")
                self.assertEqual(campaign, release)
                return campaign

            page.locator("#month").click()
            page.locator('#month-options [role="option"]').first.click()
            self.assertEqual(offsets(), 0)
            self.assertTrue(page.locator("#releases .no-entries").is_visible())
            page.locator("#month").click()
            page.locator('#month-options [role="option"]').nth(3).click()
            october = offsets()
            self.assertGreater(october, 0)
            self.assertEqual(page.locator(".nr-lead:visible").count(), 3)
            page.locator("#next").click()
            november = offsets()
            self.assertGreater(november, october)
            self.assertEqual(page.locator(".nr-lead:visible").count(), 7)
            page.locator("#prev").click()
            self.assertEqual(offsets(), october)

            # Drag from a real button in each direction. Neither gesture may open a card.
            for selector, delta in [('.nr-node[data-release="R01P1"][data-stage=early_bird]', -120),
                                    ('.campaign[data-id="C20"]', 120)]:
                button = page.locator(selector)
                button.hover()
                box = button.bounding_box()
                before = offsets()
                page.mouse.down()
                page.mouse.move(box["x"] + box["width"] / 2 + delta,
                                box["y"] + box["height"] / 2, steps=6)
                page.mouse.up()
                self.assertAlmostEqual(offsets(), before - delta, delta=2)
                self.assertEqual(page.locator("dialog[open]").count(), 0)

    @browser_test
    def test_model_card_and_tooltip_use_the_selected_stage(self):
        with self.offline_page(width=1440) as page:
            page.locator("#month").click()
            page.locator('#month-options [role="option"]').last.click()
            dialog = page.locator("#release-dialog")
            for model, capacity, price, other in [
                ("R02P1", "3,763Wh", "$1,614", "$1,234"),
                ("R02P2", "3,072Wh", "$1,234", "$1,614"),
            ]:
                with self.subTest(model=model):
                    node = page.locator(f'.nr-node[data-release="{model}"]')
                    # A page scroll dismisses the tooltip. Finish positioning before hovering.
                    node.evaluate("e => e.scrollIntoView({block:'center', inline:'nearest'})")
                    node.hover()
                    tip = page.locator("#tip")
                    self.assertTrue(tip.is_visible())
                    self.assertIn("5%", tip.inner_text())
                    node.click()
                    self.assertFalse(tip.is_visible())
                    self.assertEqual(dialog.locator(".nr-target").get_attribute("data-stage"), "early_bird")
                    self.assertEqual(dialog.locator(".nr-step").count(), 1)
                    self.assertIn(capacity, dialog.locator(".nr-models").inner_text())
                    self.assertIn("3,600W", dialog.locator(".nr-models").inner_text())
                    self.assertIn(price, dialog.inner_text())
                    self.assertNotIn(other, dialog.inner_text())
                    self.assertEqual(dialog.locator(".nr-benefits li").filter(has_text="500").count(), 1)
                    page.keyboard.press("Escape")
                    dialog.wait_for(state="hidden")
                    self.assertTrue(node.evaluate("e => e === document.activeElement"))

            page.locator('.nr-lead[data-release="R01P1"]').click()
            self.assertEqual(dialog.locator(".nr-step").evaluate_all("a => a.map(e => e.dataset.stage)"),
                             ["teaser", "early_bird", "official_launch"])
            self.assertIn("$50", dialog.locator(".nr-step.early_bird").inner_text())
            self.assertIn("$300", dialog.locator(".nr-step.official_launch").inner_text())
            self.assertNotIn("$50", dialog.locator(".nr-step.teaser").inner_text())
            self.assertEqual(dialog.locator(".nr-target, .reviews, .observation").count(), 0)

    @browser_test
    def test_river_mobile_separates_series_deadline_and_model_gifts(self):
        with self.offline_page(width=390) as page:
            page.locator("#releases").evaluate("e => e.scrollLeft = e.scrollWidth")
            dialog = page.locator("#release-dialog")
            for model, has_charger in [("R03P1", False), ("R03P2", True)]:
                with self.subTest(model=model):
                    node = page.locator(f'.nr-node[data-release="{model}"]')
                    node.wait_for(state="visible")
                    self.assertEqual(node.get_attribute("data-stage"), "pre_order")
                    self.assertEqual(node.get_attribute("data-start"), "2026-11-24")
                    self.assertIsNone(node.get_attribute("data-end"))
                    node.click()
                    early = dialog.locator(".nr-step[data-stage=early_bird]")
                    order = dialog.locator(".nr-step[data-stage=pre_order]")
                    self.assertEqual(dialog.locator(".nr-step").count(), 2)
                    self.assertIn("Dec 31", early.locator("time").inner_text())
                    self.assertEqual(early.locator("li").filter(has_text=re.compile(r"\b60\b")).count(), 1)
                    self.assertNotIn("Dec 31", order.locator("time").inner_text())
                    charger = re.compile(r"\b20\s*W\b")
                    self.assertEqual(order.locator("li").filter(has_text=charger).count(), int(has_charger))
                    self.assertNotRegex(early.inner_text(), charger)
                    self.assertIn("12V", order.inner_text().replace(" ", ""))
                    self.assertEqual(dialog.locator("a.milled-link:last-child").count(), 1)
                    query = parse_qs(urlsplit(dialog.locator("a.milled-link").get_attribute("href")).query)
                    self.assertEqual((query["dt_start"], query["dt_end"]), (["2026-11-04"], ["2026-12-31"]))
                    self.assertTrue(page.locator("#drawer-content").evaluate("e => e.scrollWidth <= e.clientWidth"))
                    dialog.locator(".close").click()

    @browser_test
    def test_apex_keeps_undated_signup_off_axis_and_promotion_terms_out_of_card(self):
        self.data = json.loads(EXAMPLES["BLUETTI"].read_text(encoding="utf-8"))
        with self.offline_page(width=1440) as page:
            page.locator("#month").click()
            page.locator('#month-options [role="option"]').last.click()
            node = page.locator('.nr-node[data-release="R02"]')
            self.assertIsNone(node.get_attribute("data-start"))
            self.assertEqual(node.get_attribute("data-end"), "2026-11-18")
            node.click()
            dialog = page.locator("#release-dialog")
            self.assertEqual(dialog.locator(".nr-step.teaser time").count(), 0)
            self.assertIn("alert", dialog.locator(".nr-step.teaser").inner_text().lower())
            self.assertNotIn("Nov 4", dialog.inner_text())
            self.assertNotIn("Apex 300", dialog.inner_text())
            self.assertNotIn("Lucky Wheel", dialog.inner_text())

    @browser_test
    def test_missing_stages_and_observations_cannot_create_timeline_dates(self):
        self.card_fixture()
        self.data["evidence"] = [dict(id="E1", url="https://example.org/", captured_at="2026-01-11T01:00:00Z")]
        release = self.sample_release("R1", "M1")
        fact = dict(kind="regular_sales", phase="regular_sales", product_ids=["M1"], evidence_ids=["E1"],
                    basis="observed", summary="Ordinary orders observed.")
        release["observations"] = [fact, dict(fact, basis="inferred", date="2026-01-09")]
        self.sample_release("R2", "M2", ("announcement", "2026-01-02", None), ("pre_order", None, None))
        self.sample_release("R3", "M3", ("teaser", "2026-01-03", None),
                            ("official_launch", "2026-01-10", None))
        with self.offline_page() as page:
            self.assertEqual(page.locator(".nr-lead").get_attribute("data-release"), "M3")
            self.assertEqual(page.locator(".nr-node").count(), 2)
            teaser = page.locator(".nr-node.teaser")
            launch = page.locator(".nr-node.official_launch")
            self.assertEqual(teaser.get_attribute("data-end"), launch.get_attribute("data-start"))
            self.assertIsNone(launch.get_attribute("data-end"))
            self.assertAlmostEqual(teaser.bounding_box()["x"] + teaser.bounding_box()["width"],
                                   launch.bounding_box()["x"], delta=3)
            launch.click()
            dialog = page.locator("#release-dialog")
            self.assertEqual(dialog.locator(".nr-step").count(), 2)
            self.assertNotIn(fact["summary"], dialog.inner_text())

    def test_render_only_embeds_supplied_copy(self):
        # Bypass validation deliberately. Only the JSON production and validation
        # stages handle language.
        self.data["campaigns"][0]["mechanics"][0]["conditions"].append("会员专享")
        source = self.folder / "result.json"
        raw = json.dumps(self.data, ensure_ascii=False).encode("utf-8")
        source.write_bytes(raw)
        report = render.render_file(source).read_text(encoding="utf-8")
        self.assertEqual(source.read_bytes(), raw)
        self.assertEqual(embedded_result(report), self.data)

    def test_subcampaign_conditions_stay_in_json_only(self):
        data = embedded_result(render.render_html(self.source, self.template))
        children = [c for c in data["campaigns"] if c["level"] == "L2"]
        self.assertEqual(sum(len(c.get("conditions", [])) for c in children), 67)
        card = self.template.split("function campaignCard(c) {", 1)[1].split("function releaseCard", 1)[0]
        self.assertNotIn("child.conditions", card)
        self.assertIn("child.name_evidence_id", card)
        self.assertIn("dates(child)", card)

    def test_special_characters_cannot_close_data_script(self):
        title = 'Café 😀 & "Q4" <b>5% OFF</b> <!-- </ScRiPt><script>bad()</script>'
        markers = render.MARKER + render.RELEASE_MARKER + render.LOGO_MARKER + render.MONTH_MARKER
        self.data["metadata"]["brand"] = title
        self.data["evidence"][0]["excerpt"] = "原文 " + title
        self.data["campaigns"][0]["name"] = title + markers + "".join(render.FOOTER_LINKS)
        self.data["new_releases"][0]["products"][0]["name"] = title + markers
        self.data["evidence"][0]["url"] += "?a=1&b=2"
        raw = json.dumps(self.data, ensure_ascii=False)
        html = render.render_html(raw, self.template)
        self.assertEqual(html.lower().count("</script>"), self.template.lower().count("</script>"))
        self.assertNotIn("<script>bad()", html)
        self.assertEqual(embedded_result(html), self.data)
        self.assertIn(title + markers, [m["name"] for m in embedded_result(html, "release-view")["models"]])

    def test_single_day_without_records(self):
        self.data["metadata"]["period"]["end"] = self.data["metadata"]["period"]["start"]
        for key in ("campaigns", "new_releases", "evidence", "decisions"):
            self.data[key] = []
        self.data["coverage"] = {
            "wayback": {"status": "complete", "gaps": []},
        }
        html = render.render_html(json.dumps(self.data), self.template)
        self.assertEqual(embedded_result(html), self.data)
        self.assertEqual(embedded_result(html, "release-view"), {"models": [], "campaigns": []})

    def test_template_requires_a_single_slot(self):
        for broken in ("<html></html>", self.template * 2):
            with self.assertRaisesRegex(ValueError, "RESULT_JSON"):
                render.render_html(self.source, broken)
        for marker in (render.LOGO_MARKER, render.MONTH_MARKER, render.RELEASE_MARKER, *render.FOOTER_LINKS):
            for replacement in ("", marker * 2):
                with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, re.escape(marker)):
                    render.render_html(self.source, self.template.replace(marker, replacement))

    def test_profile_requires_matching_brand_market_and_model_not_local_ids(self):
        self.card_fixture()
        release = self.sample_release("R01", "R01P1", ("official_launch", "2026-01-10", None))
        for brand, market, model, matched in [
            ("Other", "US", "TITAN 5000 Plus", False),
            ("EcoFlow", "DE", "TITAN 5000 Plus", False),
            ("EcoFlow", "US", "Unlisted", False),
            ("EcoFlow", "US", "TITAN 5000 Classic", True),
        ]:
            with self.subTest(brand=brand, market=market, model=model):
                self.data["metadata"].update(brand=brand, market=market)
                release["products"][0]["name"] = model
                report = render.render_html(json.dumps(self.data), self.template)
                row, = embedded_result(report, "release-view")["models"]
                if matched:
                    self.assertEqual((row["capacity_wh"], row["output_w"]), (5000, 4000))
                    self.assertTrue(row["image"].startswith("data:image/"))
                else:
                    self.assertFalse({"image", "capacity_wh", "output_w"} & row.keys())

    def test_brand_logo_embedded_by_name(self):
        self.data["metadata"]["brand"] = "ecoflow"
        report = render.render_html(json.dumps(self.data), self.template)
        asset = (render.LOGOS / "EcoFlow.png").read_bytes()
        uri = f"data:image/png;base64,{b64encode(asset).decode('ascii')}"
        self.assertIn(f'data-image="{uri}"', report)
        self.assertEqual(embedded_result(report), self.data)

    def test_reports_use_the_us_field_samples(self):
        for brand, main, children, benefits, terms, releases, page in [
            ("Jackery", 19, 8, 167, 15, 1, "/pages/member-sale"),
            ("EcoFlow", 27, 49, 65, 12, 3, "/pages/outdoor-sale"),
            ("BLUETTI", 17, 3, 64, 2, 5, "/pages/bluetti-discount"),
        ]:
            with self.subTest(brand=brand):
                data = json.loads(EXAMPLES[brand].read_text(encoding="utf-8"))
                meta = data["metadata"]
                self.assertEqual((meta["brand"], meta["market"]), (brand, "US"))
                self.assertEqual(meta["period"], {"start": "2026-07-01", "end": "2026-11-30"})
                self.assertFalse(meta["is_example"])
                self.assertIn(page, {urlsplit(e["url"]).path for e in data["evidence"]})
                self.assertEqual(data["coverage"]["wayback"]["status"], "partial")
                self.assertEqual(meta["schema_version"], "0.9.0-draft")
                self.assertEqual(set(data["coverage"]), {"wayback"})
                self.assertNotIn("emails", data)
                self.assertNotIn("milled.com", json.dumps(data).lower())
                self.assertEqual(len(data["new_releases"]), releases)
                campaigns = data["campaigns"]
                self.assertEqual(Counter(c["level"] for c in campaigns), {"L1": main, "L2": children})
                self.assertEqual(sum(len(c["mechanics"]) for c in campaigns), benefits)
                self.assertEqual(sum("coupon_terms" in c for c in campaigns), terms)
                self.assertFalse(any(c.get("bulk_prices") for c in campaigns))

    def test_ecoflow_offer_sources_in_main_and_supplemental_layouts(self):
        data = embedded_result(render.render_html(self.source, self.template))
        campaigns = data["campaigns"]
        evidence = {e["id"]: e for e in data["evidence"]}
        layouts = [layout for c in campaigns for layout in [c, *c.get("supplemental_layouts", [])]]
        sections = {s["section_id"]: s for layout in layouts for s in layout["sections"]}
        self.assertEqual(len(sections), 185)
        cards = [p for section in sections.values() for p in section["products"]]
        self.assertEqual(len(cards), 1078)
        links = [p["url"] for p in cards if "url" in p]
        self.assertEqual(len(links), 1062)
        self.assertEqual(sum("?variant=" in url for url in links), 933)
        self.assertTrue(all(urlsplit(url).hostname == "us.ecoflow.com" for url in links))
        offers = [o for c in campaigns for o in c["offers"]]
        daily = [o for c in campaigns for m in c["mechanics"]
                 for day in m.get("daily_offers", []) for o in day["offers"]]
        self.assertEqual(Counter(o["price_type"] for o in offers), {"regular_min": 844, "flash": 61})
        self.assertEqual(Counter(o["price_type"] for o in daily), {"flash": 8})
        # The Nov 12 replay URL contained recipient tracking codes.
        redacted = {f"E{i:04}" for i in range(839, 853)}
        for offer in offers + daily:
            section = sections[offer["section_id"]]
            self.assertIn(offer["item_id"], [p.get("item_id") for p in section["products"]])
            source = evidence[offer["evidence_id"]]
            if source["id"] in redacted:
                self.assertIsNone(source["snapshot_url"])
                self.assertEqual(source["url"], "https://us.ecoflow.com/pages/black-friday")
                redacted.remove(source["id"])
            else:
                self.assertTrue(source["snapshot_url"])
        self.assertFalse(redacted)
        # Q209. Three pairs of differing flash prices have no confirmed round.
        flash = next(c for c in campaigns if c["id"] == "C08M")
        for item, prices in (("P0101", [3504, 3505]), ("P0083", [2563, 2601]), ("P0029", [474, 948])):
            pair = [o for o in flash["offers"] if o["item_id"] == item]
            self.assertEqual(sorted(o["sale_price"] for o in pair), prices)
            self.assertTrue(all(o["round_id"] is None for o in pair))

    def test_missing_logo_does_not_use_brand_as_path(self):
        for brand in ("Other Brand", "../logos/EcoFlow"):
            self.data["metadata"]["brand"] = brand
            report = render.render_html(json.dumps(self.data), self.template)
            self.assertIn('data-image=""', report)
            self.assertNotIn(render.LOGO_MARKER, report)

    def test_cli_logo_override_preserves_local_file(self):
        logo = self.folder / "品牌.svg"
        asset = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="2"/></svg>'
        logo.write_bytes(asset)
        output = self.folder / "report.html"
        result = self.cli(EXAMPLE, "--logo", logo, "-o", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = output.read_text(encoding="utf-8")
        self.assertIn("data:image/svg+xml;base64," + b64encode(asset).decode("ascii"), report)
        self.assertNotIn(str(logo), report)
        self.assertNotEqual(self.cli(EXAMPLE, "--logo", logo, "-o", logo).returncode, 0)
        self.assertEqual(logo.read_bytes(), asset)
        for invalid in (EXAMPLE, self.folder / "missing.png"):
            self.assertNotEqual(self.cli(EXAMPLE, "--logo", invalid, "-o", output).returncode, 0)
            self.assertEqual(output.read_text(encoding="utf-8"), report)

    def test_legacy_payloads_are_never_embedded(self):
        for version in ("0.6.0-draft", "0.7.0-draft", "0.8.0-draft"):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "schema_version"):
                self.data["metadata"]["schema_version"] = version
                render.render_html(json.dumps(self.data), self.template)
        for parent, key, value in [(None, "emails", []), ("coverage", "milled", {})]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                data = json.loads(self.source)
                node = data[parent] if parent else data
                node[key] = value
                render.render_html(json.dumps(data), self.template)

    def test_reject_bad_json_and_unsupported_version(self):
        self.data["metadata"]["schema_version"] = "0.5.0-draft"
        for raw in ("{", "[]", '{"id":1,"id":2}', '{"value":NaN}',
                    json.dumps(self.data)):
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError):
                render.render_html(raw, self.template)

    def test_bad_period_currency_and_missing_fields(self):
        for path, value in [
            ("metadata.period.start", "2026-12-01"),
            ("metadata.period.end", "2026-02-30"),
            ("metadata.currency", "$"),
            ("evidence", None),
            ("campaigns", [1]),
            ("coverage.wayback", None),
        ]:
            data = json.loads(self.source)
            *parents, key = path.split(".")
            node = data
            for name in parents:
                node = node[name]
            if value is None:
                del node[key]
            else:
                node[key] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                render.render_html(json.dumps(data), self.template)

    def test_cli_resolves_assets_and_writes_beside_input(self):
        source = self.folder / "样本" / "result.json"
        source.parent.mkdir()
        source.write_text(self.source, encoding="utf-8-sig")
        result = self.cli(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            source.with_name("report.html").read_text(encoding="utf-8"),
            REPORT.read_text(encoding="utf-8"),
        )

    def test_cli_explicit_output_and_failure_preserve_existing_files(self):
        output = self.folder / "new folder" / "preview.html"
        source = self.folder / "result.json"
        source.write_text(self.source, encoding="utf-8")
        result = self.cli(source, "-o", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output.read_text(encoding="utf-8"), REPORT.read_text(encoding="utf-8"))
        original = output.read_bytes()
        for protected in (source, render.TEMPLATE):
            before = protected.read_bytes()
            with self.assertRaises(ValueError):
                render.render_file(source, protected)
            self.assertEqual(protected.read_bytes(), before)
        source.write_text("{", encoding="utf-8")
        result = self.cli(source, "--output", output)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(output.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
