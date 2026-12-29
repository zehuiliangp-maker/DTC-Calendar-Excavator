"""可选的 EcoFlow 示例交互测试。只使用已安装的 Playwright 和 Chromium。"""

from pathlib import Path
import shutil
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


REPORT = Path(__file__).resolve().parents[1] / "examples/ecoflow-us-2026-07_11/report.html"


@unittest.skipUnless(sync_playwright, "Playwright is not installed")
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        runtime = sync_playwright().start()
        cls.addClassCleanup(runtime.stop)
        chromium = (shutil.which("chromium") or shutil.which("chromium-browser")
                    or runtime.chromium.executable_path)
        if not Path(chromium).is_file():
            raise unittest.SkipTest("Chromium is not installed")
        cls.browser = runtime.chromium.launch(executable_path=chromium)
        cls.addClassCleanup(cls.browser.close)

    def test_desktop(self):
        self.check_calendar(1440)

    def test_mobile(self):
        self.check_calendar(390)

    def check_calendar(self, width):
        with self.browser.new_page(
            viewport={"width": width, "height": 880}, offline=True, reduced_motion="reduce"
        ) as page:
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
            page.set_default_timeout(5000)
            page.set_content(REPORT.read_text(encoding="utf-8"))
            page.evaluate("document.fonts.ready")
            self.assertTrue(page.locator("#report-transcript[hidden]").count())
            self.check_timelines(page)
            self.check_releases(page)
            self.check_black_friday(page)
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            self.assertEqual(errors, [])

    def check_card(self, page):
        period = page.locator("#record-name .period-chip")
        self.assertTrue(period.is_visible())
        self.assertRegex(period.inner_text(), r"[A-Z][a-z]{2} \d+")
        self.assertNotRegex(period.inner_text(), r"\b20\d{2}\b")
        discount = page.locator("#record-period")
        self.assertTrue(discount.is_visible())
        self.assertEqual(discount.evaluate("el => getComputedStyle(el).fontWeight"), "400")
        self.assertNotRegex(
            page.locator("#panel").inner_text(),
            r"(?i)\b(?:[EJLGTF]|PR|SKU)\d+\b|web\.archive\.org|coupon terms|member(?:-only)? (?:price|offer)",
        )

    def open_products(self, page):
        title = page.locator(".products > summary")
        self.assertEqual(title.inner_text(), "Products")
        title.click()

    def check_timelines(self, page):
        page.locator("#month").click()
        page.get_by_role("option", name="October 2026").click()
        chart = page.locator("#campaigns")
        before = chart.evaluate("el => el.scrollLeft")
        box = chart.bounding_box()
        x, y = box["x"] + 40, box["y"] + 24
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 120, y, steps=5)
        page.mouse.up()
        after = chart.evaluate("el => el.scrollLeft")
        self.assertLess(after, before)
        self.assertAlmostEqual(after, page.locator("#releases").evaluate("el => el.scrollLeft"), delta=1)

        page.locator('.campaign[data-id="J8"]').click()
        self.assertEqual(page.locator(".benefits .perk-tag").first.inner_text(), "Flash Sale")
        self.open_products(page)
        self.check_card(page)
        for section in (".benefits", ".products"):
            self.assertEqual(page.locator(section + " .flash-window").all_inner_texts(),
                             ["≈ Sep 20 – 21", "≈ Sep 24 – 27"])
        page.locator("#close").click()
        page.locator("#month").click()
        page.get_by_role("option", name="November 2026").click()

    def check_releases(self, page):
        page.locator('.nr-lead[data-release="TITAN1"]').click()
        self.check_card(page)
        page.locator('.phase[data-stage="official_launch"] > summary').click()
        bundles = page.locator("#record > .bundles")
        self.assertTrue(bundles.locator(".offer").first.is_visible())
        self.assertEqual(bundles.locator(".offer").first.locator(".sku").inner_text(), "SKU EFTITANP-US")
        self.assertGreater(bundles.locator(".offer").count(), 1)
        page.locator("#close").click()

        page.locator('.nr-lead[data-release="G2"]').click()
        self.check_card(page)
        code = page.locator('.mechanic:has([data-kind="Discount Code"])')
        self.assertEqual(code.locator(".perk-title").inner_text(), "DG4EDM · 5% off")
        self.assertIn("Nov 4 to Dec 7", code.locator(".benefit-terms").inner_text())
        page.locator("#close").click()

        page.locator('.nr-lead[data-release="G4"]').click()
        self.check_card(page)
        self.assertEqual(page.locator("#record .phase").count(), 1)
        tags = page.locator('#record [data-stage="pre_launch"] .perk-tag').all_inner_texts()
        self.assertIn("Subscription", tags)
        self.assertIn("Preorder", tags)
        self.assertEqual(bundles.locator(".offer-price").all_inner_texts(), ["$309"])
        self.assertNotIn("5%", page.locator("#panel").inner_text())
        page.locator("#close").click()

    def check_black_friday(self, page):
        # 在窄屏上从新品轴滚动到月底，确认促销轴也能打开黑五。
        page.locator("#releases").evaluate("el => el.scrollLeft = el.scrollWidth")
        page.locator('.campaign[data-id="L5"]').click()
        self.open_products(page)
        page.locator(".products .toggle-all").click()
        self.check_card(page)
        products = page.locator(".products").inner_text()
        self.assertNotRegex(products, r"\bNov\s+\d+|2026")
        # These observations have no verified SKU, even when the names match.
        self.assertEqual(products.count("TITAN 5000 Classic"), 2)
        for name, prices in [("Smart Generator 3000 (Dual Fuel)", ["$599", "$689"]),
                             ("GLACIER Classic 55L + 2 × Plug-in Battery", ["$699", "$809"])]:
            offers = page.locator(".products .offer").filter(has=page.get_by_text(name, exact=True))
            self.assertEqual(offers.locator(".offer-price").all_inner_texts(), prices)
        self.assertNotIn(" / $", products)
        self.assertTrue(page.locator("#record").evaluate("el => el.scrollWidth <= el.clientWidth + 1"))

    def test_new_brand_across_years(self):
        import json
        from tempfile import TemporaryDirectory
        from urllib.parse import parse_qs, urlsplit
        from test_calendar import sample, render_file

        data = sample()
        c = data['campaigns'][0]
        c['benefits'] = [
            dict(category='Gift', title='Free bag', detail='On orders over £50.', source_id='S'),
            dict(category='Flash Sale', title='48 hours', detail='While stocks last.', source_id='S'),
        ]
        c['flash_sales'] = [dict(id='F1', start='2028-01-01', end='2028-01-02',
                                 timing='published', source_id='S')]
        for product in c['products']:
            product.update(round_id='F1', observed_on='2028-01-01')
        c['products'][0].update(sku='A1', price='£89.50', condition='With a case')
        c['products'].insert(0, dict(name='Mini', sku='A1', price='£1,099', label='Featured',
                                     observed_on='2027-12-29', source_id='S'))
        phases = data['new_releases'][0]['models'][0]['phases']
        phases.insert(0, dict(type='pre_launch', start='2027-12-27', end='2027-12-28', refs=['S'],
                              products=[dict(kind='standalone', name='Mini', sku='A1', price='£109',
                                             observed_on='2027-12-27', source_id='S')]))
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / 'result.json'
            source.write_text(json.dumps(data), encoding='utf-8')
            html = render_file(source).read_text(encoding='utf-8')
        with self.browser.new_page(offline=True, reduced_motion='reduce') as page:
            page.set_default_timeout(4000)
            errors = []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.set_content(html)
            page.evaluate('document.fonts.ready')
            self.assertEqual(page.locator('#period').inner_text(), 'Dec 27, 2027 – Feb 5, 2028')
            page.locator('#prev').click()
            page.locator('.campaign[data-id="C"]').click()
            self.assertEqual(page.locator('.period-chip').inner_text(), 'Dec 28 – Jan 2')
            self.assertEqual(page.locator('.benefits .perk-tag').first.inner_text(), 'Flash Sale')
            self.open_products(page)
            self.assertEqual(page.locator('.products .flash-window').inner_text(), 'Jan 1 – 2')
            self.assertEqual(page.locator('.products .offer-price').all_inner_texts(), ['£89.50', '£12'])
            self.assertEqual(page.locator('.products .qualifier').inner_text(), 'With a case')
            self.assertEqual(page.locator('.products .placement').count(), 1)
            self.assertEqual(page.evaluate("JSON.parse(document.querySelector('#result').textContent)"), data)
            transcript = page.locator('#report-transcript[hidden]').text_content()
            self.assertIn('Mini · £1,099', transcript)
            self.assertIn('Observed 2027-12-29', transcript)
            self.assertIn('Mini · £109', transcript)
            link = page.locator('.milled-link').get_attribute('href')
            self.assertEqual(parse_qs(urlsplit(link).query)['countries[]'], ['gb'])
            page.locator('#close').click()
            page.locator('.nr-lead[data-release="M"]').click()
            self.assertFalse(page.locator('.panel-tools').is_visible())
            self.assertNotIn('NaN', page.locator('body').inner_text())
            self.assertEqual(page.locator('.bundles .offer-price').inner_text(), '£99')
            self.assertEqual(errors, [])
