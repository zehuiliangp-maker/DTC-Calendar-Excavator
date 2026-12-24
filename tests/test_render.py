"""离线渲染回归测试，只使用 Python 标准库。"""

from base64 import b64encode
from collections import Counter
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/marketing-calendar/scripts/render.py"
EXAMPLE = ROOT / "examples/result.json"
REPORT = ROOT / "examples/report.html"
spec = importlib.util.spec_from_file_location("render", SCRIPT)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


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

    def test_offline_example_is_reproducible(self):
        report = render.render_html(self.source, self.template)
        self.assertEqual(self.template.count(render.MARKER), 1)
        self.assertNotIn(self.data["metadata"]["brand"], self.template)
        self.assertNotIn(render.MARKER, report)
        self.assertEqual(report, REPORT.read_text(encoding="utf-8"))
        self.assertEqual(embedded_result(report), self.data)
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

    def test_example_only_fills_the_english_template(self):
        report = REPORT.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"[\u3400-\u9fff]", report))
        # Removing the payload, logo and two URLs must recover the exact template.
        payload = re.search(r'<script id="result" type="application/json">\n(.*?)\n</script>', report, re.S)
        self.assertIsNotNone(payload)
        restored = report[:payload.start(1)] + render.MARKER + report[payload.end(1):]
        restored = re.sub(r'data-image="data:[^"]+"', 'data-image="{{BRAND_LOGO}}"', restored)
        for marker, url in render.FOOTER_LINKS.items():
            restored = restored.replace(url, marker)
        self.assertEqual(restored, self.template)

    def test_non_english_card_text_cannot_overwrite_a_report(self):
        source = self.folder / "result.json"
        output = self.folder / "report.html"
        output.write_text("previous report", encoding="utf-8")
        self.data["campaigns"][2]["mechanics"][0]["conditions"].append("会员专享")
        source.write_text(json.dumps(self.data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, r"campaigns\[2\]\.mechanics\[0\]\.conditions\[\d+\].*English"):
            render.render_file(source)
        self.assertEqual(output.read_text(encoding="utf-8"), "previous report")

    def test_english_check_includes_collapsed_and_linked_content(self):
        for key, record in [
            ("campaigns", {"name": "新年促销"}),
            ("campaigns", {"level": "L2", "conditions": ["仅限两件"]}),
            ("campaigns", {"mechanics": [{"reward": "获得积分"}]}),
            ("campaigns", {"offers": [{"conditions": ["不含运费"]}]}),
            ("campaigns", {"supplemental_layouts": [{"sections": [{"products": [{"name": "电池"}]}]}]}),
            ("new_releases", {"stages": [{"name": "预售"}]}),
            ("emails", {"subject": "冬日优惠"}),
        ]:
            with self.subTest(record=record), self.assertRaisesRegex(ValueError, "English"):
                render.render_html(json.dumps({**self.data, key: [record]}), self.template)

    def test_special_characters_cannot_close_data_script(self):
        title = 'Café 😀 & "Q4" <b>5% OFF</b> <!-- </ScRiPt><script>bad()</script>'
        self.data["metadata"]["brand"] = title
        self.data["evidence"][0]["excerpt"] = "原文 " + title
        self.data["emails"] = [{"subject": "Winter sale", "preheader": "预览"}]
        self.data["campaigns"][0]["name"] = title + render.MARKER + render.LOGO_MARKER + "".join(render.FOOTER_LINKS)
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
        for marker in (render.LOGO_MARKER, *render.FOOTER_LINKS):
            with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, re.escape(marker)):
                render.render_html(self.source, self.template.replace(marker, ""))

    def test_brand_logo_embedded_by_name(self):
        self.data["metadata"]["brand"] = "ecoflow"
        report = render.render_html(json.dumps(self.data), self.template)
        asset = (render.LOGOS / "EcoFlow.png").read_bytes()
        uri = f"data:image/png;base64,{b64encode(asset).decode('ascii')}"
        self.assertIn(f'data-image="{uri}"', report)
        self.assertEqual(embedded_result(report), self.data)

    def test_ecoflow_report_uses_the_january_field_test(self):
        fixture = ROOT / "tests/fixtures/ecoflow-us-2026-01.json"
        sample = json.loads(fixture.read_text(encoding="utf-8"))
        meta = self.data["metadata"]
        self.assertEqual((meta["brand"], meta["market"]), ("EcoFlow", "US"))
        self.assertEqual(meta["period"], {"start": sample["from"], "end": sample["to"]})
        self.assertFalse(meta["is_example"])
        # P08 independently captured these pages, sometimes on different dates.
        paths = {urlsplit(e["url"]).path for e in self.data["evidence"]}
        self.assertTrue({p["path"] for p in sample["expected_homepage_links"]} <= paths)
        self.assertEqual(self.data["coverage"]["wayback"]["status"], "partial")
        milled = self.data["coverage"]["milled"]
        self.assertEqual(milled["status"], "access_restricted")
        self.assertTrue(any(g["scope"] == "archive" for g in milled["gaps"]))
        self.assertEqual(self.data["emails"], [])
        self.assertEqual(self.data["new_releases"], [])
        campaigns = self.data["campaigns"]
        self.assertEqual(Counter(c["level"] for c in campaigns), {"L1": 7, "L2": 6})
        self.assertEqual(sum(len(c["mechanics"]) for c in campaigns), 40)

    def test_ecoflow_offer_sources_in_main_and_supplemental_layouts(self):
        data = embedded_result(render.render_html(self.source, self.template))
        campaigns = data["campaigns"]
        evidence = {e["id"]: e for e in data["evidence"]}
        layouts = [layout for c in campaigns for layout in [c, *c.get("supplemental_layouts", [])]]
        sections = {s["section_id"]: s for layout in layouts for s in layout["sections"]}
        self.assertEqual(len(sections), 77)
        cards = [p for section in sections.values() for p in section["products"]]
        self.assertEqual(len(cards), 397)
        links = [p["url"] for p in cards if "url" in p]
        self.assertEqual(len(links), 368)
        self.assertEqual(sum("?variant=" in url for url in links), 163)
        self.assertTrue(all(urlsplit(url).hostname == "us.ecoflow.com" for url in links))
        offers = [o for c in campaigns for o in c["offers"]]
        self.assertEqual(Counter(o["price_type"] for o in offers), {"regular_min": 253, "flash": 35})
        for offer in offers:
            section = sections[offer["section_id"]]
            self.assertIn(offer["item_id"], [p["item_id"] for p in section["products"]])
            self.assertTrue(evidence[offer["evidence_id"]]["snapshot_url"])
        # Q209. Two pairs of differing flash prices have no confirmed round.
        flash = next(c for c in campaigns if c["id"] == "C04")
        for item, prices in (("P004", [1599, 1699]), ("P071", [3999, 4099])):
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

    def test_reject_bad_json_and_unsupported_version(self):
        for raw in ("{", "[]", '{"id":1,"id":2}', '{"value":NaN}',
                    self.source.replace("0.6.0-draft", "0.5.0-draft")):
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError):
                render.render_html(raw, self.template)

    def test_bad_period_currency_and_missing_fields(self):
        for path, value in [
            ("metadata.period.start", "2026-02-01"),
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
