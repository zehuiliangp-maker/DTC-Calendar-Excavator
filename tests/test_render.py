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

    def card_fixture(self, version="0.7.0-draft"):
        campaign = dict(id="C1", name="January", level="L1", start={"date": "2026-01-01"},
                        end={"date": "2026-01-31"}, mechanics=[], sections=[], offers=[])
        self.data = dict(
            metadata=dict(schema_version=version, brand="Sample", market="US", currency="USD",
                          timezone="America/New_York", period=dict(start="2026-01-01", end="2026-01-31")),
            campaigns=[campaign], new_releases=[], emails=[], decisions=[], evidence=[],
            coverage=dict(wayback={}, milled=dict(status="not_run", gaps=[])),
        )
        return campaign

    @browser_test
    def test_independent_card_sections_and_shortcuts_reset_on_reopen(self):
        with self.offline_page(width=375) as page:
            campaign = page.locator('.campaign[data-id="C01"]')
            campaign.click()
            sections = page.locator("#record > details:is(.benefits,.products,.emails)")
            self.assertEqual(sections.locator(":scope > summary").all_text_contents(),
                             ["Benefits", "Products", "Emails"])
            self.assertEqual(page.locator("#record details[open]").count(), 0)
            page.locator("#record > .benefits > summary").click()
            for label in ("Products", "Emails"):
                page.locator("#panel-tools").get_by_role("button", name=label, exact=True).click()
                summary = page.locator(f"#record > .{label.lower()}[open] > summary")
                self.assertTrue(summary.evaluate("s => s === document.activeElement"))
            self.assertEqual(page.locator("#record > details[open]").count(), 3)
            self.assertTrue(page.locator(".emails .milled-link").is_visible())
            page.locator("#record > .emails > summary").click()
            self.assertFalse(page.locator(".emails .milled-link").is_visible())
            self.assertEqual(page.locator("#record > details[open]").count(), 2)
            page.locator("#record > .emails > summary").click()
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

    @browser_test
    def test_legacy_benefits_retain_titles_and_order(self):
        campaign = self.card_fixture("0.6.0-draft")
        campaign["mechanics"] = [
            dict(type="price_match", evidence_id="E1", reward="Price adjustment.", periods=[]),
            dict(type="coupon", evidence_id="E2", scope="Spring coupon", reward="Save $15.", periods=[]),
        ]
        with self.offline_page() as page:
            page.locator(".campaign").click()
            self.assertEqual(page.locator(".mechanic summary").all_text_contents(),
                             ["Price match", "Spring coupon"])
            self.assertEqual(page.locator(".benefit-heading, .coupon-terms, .bulk-prices").count(), 0)
            self.assertEqual(page.locator(".mechanic p").all_text_contents(),
                             ["Price adjustment.", "Save $15."])

    @browser_test
    def test_only_explicit_email_links_appear_on_campaign_and_release_cards(self):
        campaign = self.card_fixture()
        self.data["metadata"].update(timezone="America/Los_Angeles",
                                     period=dict(start="2026-12-15", end="2026-12-22"))
        campaign.update(name="Holiday", start={"date": "2026-12-15"}, end={"date": "2026-12-22"})
        self.data["campaigns"].append(dict(campaign, id="C2"))
        stage = dict(type="official_launch", start={"date": "2026-12-17"},
                     end={"date": None}, product_ids=[])
        self.data["new_releases"] = [dict(id="R1", name="Holiday", stages=[stage], products=[],
                                          start=campaign["start"], end=campaign["end"])]
        self.data["coverage"]["milled"]["status"] = "complete"

        def mail(number, subject, campaign_id=None, new_release_id=None):
            return dict(id=f"M{number:03}", subject=subject, preheader="Hidden preview",
                        campaign_id=campaign_id, new_release_id=new_release_id,
                        milled_url=f"https://milled.com/example/mail-{number}",
                        sent_at=dict(local=f"2026-12-17T09:0{number}:00-08:00"))

        shared = '冬日优惠 ⚡ <b>5% OFF</b> & </script><img src="bad">'
        self.data["emails"] = [
            mail(1, "Z campaign", "C1"), mail(2, shared, "C1", "R1"),
            mail(3, "A release", new_release_id="R1"), mail(4, "Same date, no association"),
        ]
        with self.offline_page(width=320) as page:
            emails = page.locator("#record > details.emails")
            for selector, numbers in [
                ('.campaign[data-id="C1"]', [1, 2]),
                ('.stage-dot[data-release="R1"]', [2, 3]),
                ('.campaign[data-id="C2"]', []),
            ]:
                with self.subTest(selector=selector):
                    page.locator(selector).click()
                    self.assertEqual(page.locator("#panel-tools button").all_text_contents(), ["Emails"])
                    emails.locator("summary").click()
                    self.assertEqual(emails.locator("b, img, script, .milled-link").count(), 0)
                    times = [f"Dec 17 · 09:0{n} PST" for n in numbers]
                    self.assertEqual(emails.locator("time").all_inner_texts(), times)
                    links = emails.locator("a")
                    expected = [self.data["emails"][n - 1] for n in numbers]
                    self.assertEqual(links.all_inner_texts(), [e["subject"] for e in expected])
                    for link, email in zip(links.all(), expected):
                        self.assertEqual(link.get_attribute("href"), email["milled_url"])
                        self.assertEqual(link.get_attribute("target"), "_blank")
                        self.assertIn("noopener", link.get_attribute("rel").split())
                    rows = [f"{time} {email['subject']}" for time, email in zip(times, expected)]
                    body = " ".join(rows) if rows else "No Record on Milled"
                    self.assertEqual(" ".join(emails.inner_text().split()), "Emails " + body)
                    self.assertTrue(page.locator("#record").evaluate("r => r.scrollWidth <= r.clientWidth"))
                    page.locator("#close").click()

    @browser_test
    def test_partial_email_fields_show_only_known_times_and_destinations(self):
        self.card_fixture("0.6.0-draft")
        self.data["coverage"]["milled"]["status"] = "partial"
        self.data["emails"] = [
            dict(id="M001", campaign_id="C1", subject="Preview", milled_url=None,
                 sent_at=dict(local="2025-12-30T23:45:00-05:00")),
            dict(id="M002", campaign_id="C1", subject="Original date", milled_url=None,
                 sent_at=dict(local=None, original="2026-01-10", original_timezone="UTC")),
            dict(id="M003", campaign_id="C1", subject="Unknown zone", milled_url=None,
                 sent_at=dict(local=None, original="2026-01-18T14:37", original_timezone=None)),
            dict(id="M004", campaign_id="C1", subject=None, milled_url=None,
                 sent_at=dict(local=None, original=None, original_timezone=None)),
        ]
        with self.offline_page() as page:
            page.locator(".campaign").click()
            emails = page.locator("#record > .emails")
            emails.locator("summary").click()
            self.assertEqual(emails.locator("a").count(), 0)
            self.assertEqual(emails.locator("time").all_inner_texts(), [
                "Dec 30, 2025 · 23:45 EST", "2026-01-10 UTC", "2026-01-18T14:37",
            ])
            text = emails.inner_text()
            for label in ("Original date", "Unknown zone", "Untitled email"):
                self.assertIn(label, text)
            self.assertNotRegex(text, r"No Record|View Emails|undefined|null")

    @browser_test
    def test_no_matches_requires_complete_archive_search(self):
        self.card_fixture()
        with self.offline_page() as page:
            for status in ("no_matches", "partial", "archive_not_found", "access_restricted", "failed"):
                with self.subTest(status=status):
                    self.data["coverage"]["milled"]["status"] = status
                    page.goto("about:blank")
                    page.set_content(render.render_html(json.dumps(self.data), self.template))
                    page.locator(".campaign").click()
                    emails = page.locator("#record > .emails")
                    emails.locator("summary").click()
                    expected = "No Record on Milled" if status == "no_matches" else "View Emails on Milled"
                    self.assertEqual(" ".join(emails.inner_text().split()), "Emails " + expected)
                    self.assertEqual(emails.locator("a.milled-link").count(), int(status != "no_matches"))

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
                    page.locator("#record > .emails > summary").click()
                    link = page.locator("#record > .emails .milled-link")
                    self.assertEqual(link.inner_text(), "View Emails on Milled")
                    self.assertEqual(link.get_attribute("target"), "_blank")
                    self.assertIn("noopener", link.get_attribute("rel").split())
                    url = urlsplit(link.get_attribute("href"))
                    self.assertEqual((url.scheme, url.netloc, url.path), ("https", "milled.com", "/search"))
                    self.assertEqual(parse_qs(url.query), {
                        "q": [brand], "countries[]": ["de"], "dt_mode": ["range"],
                        "dt_start": [start], "dt_end": [end],
                    })
                    page.locator("#close").click()

    def test_render_only_embeds_supplied_copy(self):
        # Bypass validation deliberately. Only the JSON production and validation
        # stages handle language, even when the source is a legacy report.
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
        self.data["emails"] = [{"subject": "Winter sale", "preheader": "预览"}]
        self.data["campaigns"][0]["name"] = title + render.MARKER + render.LOGO_MARKER + render.MONTH_MARKER + "".join(render.FOOTER_LINKS)
        self.data["evidence"][0]["url"] += "?a=1&b=2"
        raw = json.dumps(self.data, ensure_ascii=False)
        html = render.render_html(raw, self.template)
        self.assertEqual(html.lower().count("</script>"), self.template.lower().count("</script>"))
        self.assertNotIn("<script>bad()", html)
        self.assertEqual(embedded_result(html), self.data)

    def test_single_day_without_records(self):
        self.data["metadata"]["period"]["end"] = self.data["metadata"]["period"]["start"]
        for key in ("campaigns", "new_releases", "emails", "evidence", "decisions"):
            self.data[key] = []
        self.data["coverage"] = {
            "wayback": {"status": "complete", "gaps": []},
            "milled": {"status": "not_run", "gaps": []},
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
        for brand, main, children, benefits, terms, releases, emails, linked, page in [
            ("Jackery", 19, 8, 167, 15, 1, 33, 30, "/pages/member-sale"),
            ("EcoFlow", 27, 49, 65, 12, 3, 1, 1, "/pages/outdoor-sale"),
            ("BLUETTI", 17, 3, 64, 2, 5, 0, 0, "/pages/bluetti-discount"),
        ]:
            with self.subTest(brand=brand):
                data = json.loads(EXAMPLES[brand].read_text(encoding="utf-8"))
                meta = data["metadata"]
                self.assertEqual((meta["brand"], meta["market"]), (brand, "US"))
                self.assertEqual(meta["period"], {"start": "2026-07-01", "end": "2026-11-30"})
                self.assertFalse(meta["is_example"])
                self.assertIn(page, {urlsplit(e["url"]).path for e in data["evidence"]})
                self.assertEqual(data["coverage"]["wayback"]["status"], "partial")
                milled = data["coverage"]["milled"]
                self.assertEqual(milled["status"], "partial")
                self.assertTrue(any(g["scope"] == "archive" for g in milled["gaps"]))
                self.assertEqual(len(data["emails"]), emails)
                self.assertEqual(sum(bool(m["campaign_id"]) for m in data["emails"]), linked)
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

    def test_both_input_versions_preserve_original_data(self):
        for version in ("0.6.0-draft", "0.7.0-draft"):
            with self.subTest(version=version):
                self.card_fixture(version)
                self.data["emails"] = [dict(id="M001", subject="冬日优惠", campaign_id="C1")]
                self.data["coverage"]["milled"]["status"] = "complete"
                html = render.render_html(json.dumps(self.data), self.template)
                self.assertEqual(embedded_result(html), self.data)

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
            ("emails", None),
            ("campaigns", [1]),
            ("coverage.milled", None),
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
