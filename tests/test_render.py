"""离线渲染回归测试，只使用 Python 标准库。"""

from base64 import b64encode
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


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

    def test_special_characters_cannot_close_data_script(self):
        title = '品牌 😀 & "Q4" <b>5% OFF</b> <!-- </ScRiPt><script>bad()</script>'
        self.data["metadata"]["brand"] = title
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

    def test_ecoflow_example_matches_archived_sample(self):
        fixture = ROOT / "tests/fixtures/ecoflow-us-2026-01.json"
        sample = json.loads(fixture.read_text(encoding="utf-8"))
        meta = self.data["metadata"]
        self.assertEqual((meta["brand"], meta["market"]), ("EcoFlow", "US"))
        self.assertEqual(meta["period"], {"start": sample["from"], "end": sample["to"]})
        snapshots = {pair[k] for pair in sample["expected_homepage_links"]
                     for k in ("homepage_snapshot", "landing_snapshot")}
        self.assertEqual({e["snapshot_url"] for e in self.data["evidence"]}, snapshots)
        self.assertEqual(self.data["coverage"]["wayback"]["status"], "partial")
        self.assertEqual(self.data["coverage"]["milled"], {"status": "not_run", "gaps": []})
        self.assertEqual(self.data["emails"], [])
        self.assertEqual(self.data["new_releases"], [])
        campaigns = self.data["campaigns"]
        self.assertEqual(sum(c["level"] == "L1" for c in campaigns), 6)
        self.assertEqual(sum(c["level"] == "L2" for c in campaigns), 4)
        sections = [s for c in campaigns for s in c["sections"]]
        self.assertEqual(len(sections), 42)
        products = [p for s in sections for p in s["products"]]
        self.assertEqual(len(products), 262)
        self.assertEqual(sum("url" in p for p in products), 250)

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
