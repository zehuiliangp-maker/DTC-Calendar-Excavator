"""离线渲染回归测试。浏览器交互测试仅在已有 Playwright 和 Chromium 时运行。"""

from base64 import b64encode
from collections import Counter
from contextlib import contextmanager
from datetime import date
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


def embedded_result(html):
    (payload,) = re.findall(
        r'<script id="result" type="application/json">(.*?)</script>', html, re.DOTALL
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
        for brand, path in EXAMPLES.items():
            with self.subTest(brand=brand):
                source = path.read_text(encoding="utf-8")
                report = path.with_name("report.html").read_text(encoding="utf-8")
                self.assertNotIn(brand, self.template)
                self.assertNotIn(render.MARKER, report)
                self.assertEqual(render.render_html(source, self.template), report)
                self.assertEqual(embedded_result(report), json.loads(source))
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
        # Removing the payload, calendar columns, logo and URLs must recover the exact template.
        self.assertNotRegex(self.template, r"[\u3400-\u9fff]")
        for brand, path in EXAMPLES.items():
            with self.subTest(brand=brand):
                report = path.with_name("report.html").read_text(encoding="utf-8")
                payload = re.search(r'<script id="result" type="application/json">\n(.*?)\n</script>', report, re.S)
                self.assertIsNotNone(payload)
                restored = report[:payload.start(1)] + render.MARKER + report[payload.end(1):]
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
            page.set_default_timeout(4000)
            requests, errors = [], []
            page.on("request", lambda request: requests.append(request.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_content(render.render_html(json.dumps(self.data), self.template))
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

    @browser_test
    def test_independent_card_sections_and_shortcuts_reset_on_reopen(self):
        with self.offline_page(width=375) as page:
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
        brand = "A&B + Café #1"
        self.data["metadata"].update(brand=brand, market="Germany")
        stage = dict(type="official_launch", start={"date": "2026-01-10"},
                     end={"date": None}, product_ids=[])
        self.data["new_releases"] = [
            dict(id="R1", name="Winter", start={"date": "2025-12-30"}, end={"date": "2026-02-02"},
                 stages=[stage], products=[]),
            dict(id="R2", name="Launch", start=stage["start"], end=stage["end"],
                 stages=[stage], products=[]),
            dict(id="R3", name="Undated", start={"date": None}, end={"date": None},
                 stages=[], products=[]),
        ]
        with self.offline_page() as page:
            for selector, start, end in [
                ('.campaign[data-id="C1"]', "2026-01-04", "2026-01-15"),
                ('.campaign[data-id="C2"]', "2026-01-09", "2026-02-15"),
                ('.stage-dot[data-release="R1"]', "2025-12-30", "2026-02-02"),
                ('.release[data-id="R2"]', "2026-01-10", "2026-01-10"),
                ('.release[data-id="R3"]', "2026-01-01", "2026-01-31"),
            ]:
                with self.subTest(selector=selector):
                    page.locator(selector).click()
                    self.assertEqual(page.locator("#record details[open]").count(), 0)
                    self.assertEqual(page.locator("#panel-tools button").count(), 0)
                    self.assertEqual(page.locator("#record a[href^='https://milled.com/']").count(), 1)
                    self.assertEqual(page.locator("#record > details").count(), 0)
                    link = page.locator("#record > a.milled-link:last-child")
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
                    page.locator("#close").click()

    @browser_test
    def test_all_us_release_cards_show_the_reviewed_facts_offline(self):
        for brand, source in EXAMPLES.items():
            self.data = json.loads(source.read_text(encoding="utf-8"))
            with self.offline_page(width=390) as page:
                first_day = date.fromisoformat(self.data["metadata"]["period"]["start"]).replace(day=1)
                for release in self.data["new_releases"]:
                    rid = release["id"]
                    with self.subTest(brand=brand, release=rid):
                        dot = page.locator(f'.stage-dot[data-release="{rid}"]').first
                        day = date.fromisoformat(dot.get_attribute("data-date"))
                        # Only the visible part of a month has interactive release rows on mobile.
                        page.locator("#releases .days > div").nth((day - first_day).days).scroll_into_view_if_needed()
                        dot.wait_for(state="visible")
                        page.locator(f'.release[data-id="{rid}"]').click()
                        statuses = page.locator(".reviews .review-status").evaluate_all(
                            "nodes => nodes.map(node => node.dataset.status)")
                        self.assertCountEqual(statuses, [r["status"] for r in release["phase_reviews"]])
                        self.assertNotIn("not_checked", statuses)
                        self.assertEqual(page.locator(".publication.observation").count(),
                                         len(release["observations"]))
                        text = page.locator("#record").text_content()
                        for row in release["phase_reviews"] + release["observations"]:
                            self.assertIn(row["summary"], text)
                        page.locator("#close").click()

    @browser_test
    def test_apex_groups_observations_but_keeps_plan_and_cutoff_separate(self):
        self.data = json.loads(EXAMPLES["BLUETTI"].read_text(encoding="utf-8"))
        with self.offline_page(width=1440) as page:
            page.locator("#month").click()
            page.locator('#month-options [role="option"]').last.click()
            dots = page.locator('.stage-dot[data-release="N02"]')
            days = dots.evaluate_all("nodes => nodes.map(n => n.dataset.date)")
            self.assertEqual(len(days), len(set(days)))
            self.assertIn("2026-11-18", days)
            self.assertEqual(max(days), "2026-11-30")
            page.locator('.planned[data-release="N02"][data-date="2026-11-04"]').click()
            self.assertIn("Planned", page.locator(".publication.selected").inner_text())
            page.locator("#close").click()
            dot = page.locator('.grouped[data-release="N02"][data-date="2026-11-05"]')
            dot.click()
            self.assertEqual(page.locator(".publication.selected").count(), int(dot.get_attribute("data-count")))
            self.assertIn("Observed", page.locator(".publication.selected").all_inner_texts()[-1])
            self.assertIn("Latest known stage end", page.locator("#record-period").inner_text())
            self.assertEqual(page.locator(".reviews details").count(), 3)
            self.assertEqual(page.locator("#record details[open]").count(), 0)
            prize = page.locator(".observation").filter(has_text="Giveaway entry")
            prize.locator("summary").click()
            self.assertIn("chance to win", prize.inner_text().lower())
            self.assertIn("20261022073234", prize.locator(".evidence-link").first.get_attribute("href"))
            switch = page.locator(".observation").filter(has_text="December 1 is a candidate")
            switch.locator("summary").click()
            self.assertIn("Candidate", switch.inner_text())
            self.assertIn("Nov 30", switch.inner_text())
            self.assertIn("Dec 2", switch.inner_text())
            search = page.locator(".observation").filter(has_text="6:10:29 a.m.").filter(has_text="Transition window")
            search.locator("summary").click()
            self.assertIn("Dec 6", search.inner_text())
            self.assertNotIn("Candidate", search.inner_text())
            self.assertTrue(page.locator("#record > a.milled-link:last-child").is_visible())

    @browser_test
    def test_river_mobile_preserves_model_scope_and_outside_period_details(self):
        with self.offline_page(width=390) as page:
            page.locator("#month").click()
            page.locator('#month-options [role="option"]').last.click()
            dots = page.locator('.stage-dot[data-release="R03"]')
            self.assertEqual(dots.evaluate_all("els => els.map(e => e.dataset.date)"),
                             ["2026-11-04", "2026-11-24"])
            page.locator('.release[data-id="R03"]').click()
            self.assertEqual(page.locator('.reviews [data-status="unknown"]').count(), 2)
            cutoff = page.locator(".observation").filter(has_text="advertised series deadline")
            cutoff.locator("summary").click()
            self.assertIn("Dec 31", cutoff.inner_text())
            self.assertIn("20261124165708im_/", cutoff.locator(".evidence-link").first.get_attribute("href"))
            sold = page.locator(".observation").filter(has_text="Sold out").last
            self.assertIn("520 Gen4", sold.inner_text())
            self.assertNotIn("260 Gen4", sold.inner_text())
            self.assertIn("Outside period", sold.inner_text())
            self.assertIn("Dec 27", sold.inner_text())
            windows = page.locator(".observation").filter(has_text="Transition window")
            self.assertEqual(windows.count(), 3)
            self.assertIn("520 Gen4", windows.filter(has_text="Sold out").inner_text())
            page.locator("#record details").evaluate_all("els => els.forEach(e => e.open = true)")
            self.assertTrue(page.locator("#record").evaluate("r => r.scrollWidth <= r.clientWidth"))
            page.locator("#close").click()
            page.locator('.release[data-id="R03"]').click()
            self.assertEqual(page.locator("#record details[open]").count(), 0)

    @browser_test
    def test_observation_only_release_uses_market_day_without_inferred_dot(self):
        self.card_fixture()
        self.data["evidence"] = [dict(id="E1", url="https://example.org/", captured_at="2026-01-11T01:00:00Z")]
        fact = dict(kind="regular_sales", phase="regular_sales", product_ids=["M"], evidence_ids=["E1"],
                    basis="observed", summary="Ordinary orders observed.")
        self.data["new_releases"] = [dict(id="R", name="Direct launch", products=[dict(id="M", name="Unit")],
                                          start={"date": None}, end={"date": None}, stages=[],
                                          observations=[fact, dict(fact, basis="inferred", date="2026-01-09")])]
        with self.offline_page() as page:
            dot = page.locator('.stage-dot[data-release="R"]')
            self.assertEqual(dot.count(), 1)
            self.assertEqual(dot.get_attribute("data-date"), "2026-01-10")
            dot.click()
            self.assertEqual(page.locator(".publication.selected").count(), 1)
            self.assertIn("Observed", page.locator(".publication.selected").inner_text())
            self.assertIn("Candidate", page.locator("#record").inner_text())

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
        self.data["metadata"]["brand"] = title
        self.data["evidence"][0]["excerpt"] = "原文 " + title
        self.data["campaigns"][0]["name"] = title + render.MARKER + render.LOGO_MARKER + render.MONTH_MARKER + "".join(render.FOOTER_LINKS)
        self.data["evidence"][0]["url"] += "?a=1&b=2"
        raw = json.dumps(self.data, ensure_ascii=False)
        html = render.render_html(raw, self.template)
        self.assertEqual(html.lower().count("</script>"), self.template.lower().count("</script>"))
        self.assertNotIn("<script>bad()", html)
        self.assertEqual(embedded_result(html), self.data)

    def test_single_day_without_records(self):
        self.data["metadata"]["period"]["end"] = self.data["metadata"]["period"]["start"]
        for key in ("campaigns", "new_releases", "evidence", "decisions"):
            self.data[key] = []
        self.data["coverage"] = {
            "wayback": {"status": "complete", "gaps": []},
        }
        html = render.render_html(json.dumps(self.data), self.template)
        self.assertEqual(embedded_result(html), self.data)

    def test_template_requires_a_single_slot(self):
        for broken in ("<html></html>", self.template * 2):
            with self.assertRaisesRegex(ValueError, "RESULT_JSON"):
                render.render_html(self.source, broken)
        for marker in (render.LOGO_MARKER, render.MONTH_MARKER, *render.FOOTER_LINKS):
            with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, re.escape(marker)):
                render.render_html(self.source, self.template.replace(marker, ""))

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
