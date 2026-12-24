"""将已按结果规范和跨记录指南校验的 result.json 渲染为离线 HTML。"""

import argparse
from base64 import b64encode
from datetime import date
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Optional
import unicodedata


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "report-template.html"
LOGOS = TEMPLATE.parent / "logos"
IMAGE_TYPES = {
    ".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".webp": "image/webp",
}
MARKER = "{{RESULT_JSON}}"
LOGO_MARKER = "{{BRAND_LOGO}}"
GITHUB_PROFILE = "https://github.com/zehuiliangp-maker"
FOOTER_LINKS = {
    "{{REPOSITORY_URL}}": f"{GITHUB_PROFILE}/DTC-Calendar-Excavator",
    "{{PROFILE_URL}}": GITHUB_PROFILE,
}
VERSION = "0.6.0-draft"

# Only follow fields the template can display. Source excerpts, internal notes,
# URLs, email previews and campaign-wide eligibility rules stay in the JSON.
REPORT_FIELDS = {
    "brand", "market", "name", "type", "scope", "reward", "conditions",
    "bundle_items", "round_id", "subject", "original", "original_timezone",
}
REPORT_GROUPS = {
    "metadata", "campaigns", "mechanics", "tiers", "daily_offers", "offers",
    "supplemental_layouts", "sections", "products", "new_releases", "stages",
    "emails", "sent_at",
}


def _check_report_text(value, path=""):
    """Catch non-Latin copy before rendering. English wording still needs review."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in REPORT_FIELDS and key not in REPORT_GROUPS:
                continue
            if key == "conditions" and value.get("level") == "L1":
                continue
            if key in ("original", "original_timezone") and value.get("local"):
                continue
            _check_report_text(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _check_report_text(item, f"{path}[{index}]")
    elif isinstance(value, str) and not value.isascii():
        for char in value:
            if char.isalpha() and char not in "µμΩ" and not unicodedata.name(char, "").startswith("LATIN "):
                raise ValueError(f"{path} contains non-Latin text. Review the English report copy.")


def _object(pairs):
    """拒绝重复键，防止后一个值悄悄替换前一个值。"""
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"JSON 字段重复：{key}")
        obj[key] = value
    return obj


def _invalid_number(value):
    raise ValueError(f"无效的 JSON 数字：{value}")


def _check_input(data):
    """检查渲染入口所需的结构。完整 Schema 和跨记录校验在渲染前进行。"""
    if not isinstance(data, dict) or not isinstance(data.get("metadata"), dict):
        raise ValueError("缺少 metadata 对象")
    meta = data["metadata"]
    if meta.get("schema_version") != VERSION:
        raise ValueError(f"metadata.schema_version 必须为 {VERSION}")
    for key in ("brand", "market", "timezone", "currency"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"metadata.{key} 必须是非空字符串")
    if not re.fullmatch("[A-Z]{3}", meta["currency"]):
        raise ValueError("metadata.currency 必须为三位大写货币代码")

    period = meta.get("period")
    if not isinstance(period, dict):
        raise ValueError("缺少 metadata.period 对象")
    for key in ("start", "end"):
        value = period.get(key)
        try:
            if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                raise ValueError
        except ValueError:
            raise ValueError(f"metadata.period.{key} 必须是有效的 YYYY-MM-DD 日期") from None
    if period["start"] > period["end"]:
        raise ValueError("metadata.period.start 不得晚于 end")

    for key in ("campaigns", "new_releases", "emails", "evidence", "decisions"):
        rows = data.get(key)
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} 必须是对象数组")
    coverage = data.get("coverage")
    if not isinstance(coverage, dict) or not all(
        isinstance(coverage.get(k), dict) for k in ("wayback", "milled")
    ):
        raise ValueError("缺少 coverage.wayback 或 coverage.milled 对象")
    _check_report_text(data)


def _logo_uri(brand: str, logo: Optional[Path]) -> str:
    """只嵌入本地图片。品牌名只用于匹配已有文件，不用作路径。"""
    if logo is None:
        key = brand.strip().casefold()
        for path in sorted(LOGOS.glob("*")):
            if path.stem.casefold() == key and path.suffix.lower() in IMAGE_TYPES and path.is_file():
                logo = path
                break
        else:
            return ""
    mime = IMAGE_TYPES.get(logo.suffix.lower())
    if not mime:
        raise ValueError("Logo 仅支持 PNG、SVG、JPEG 或 WebP 图片")
    image = logo.read_bytes()
    if not image:
        raise ValueError("Logo 文件为空")
    if mime == "image/svg+xml":
        image = image.replace(b"\r\n", b"\n")
    return f"data:{mime};base64,{b64encode(image).decode('ascii')}"


def render_html(result_json: str, template: str, logo: Optional[Path] = None) -> str:
    """只替换一次数据占位符，保留原始 JSON 中的数值精度和字段顺序。"""
    for marker in (MARKER, LOGO_MARKER, *FOOTER_LINKS):
        if template.count(marker) != 1:
            raise ValueError(f"模板中必须恰好有一个 {marker}")
    data = json.loads(result_json, object_pairs_hook=_object, parse_constant=_invalid_number)
    _check_input(data)
    # HTML 解析器也会识别 application/json 内的结束标签。用 JSON 转义保留原文。
    safe = result_json.strip().translate(str.maketrans({
        "<": r"\u003c", ">": r"\u003e", "&": r"\u0026",
    }))
    uri = _logo_uri(data["metadata"]["brand"], logo)
    # 先替换页脚地址，避免改写原始字段中出现的同名占位符。
    for marker, url in FOOTER_LINKS.items():
        template = template.replace(marker, url)
    return template.replace(LOGO_MARKER, uri).replace(MARKER, safe)


def render_file(source: Path, output: Optional[Path] = None, logo: Optional[Path] = None) -> Path:
    """先在目标目录完整写出临时文件，再替换报告。"""
    source = Path(source)
    output = source.with_name("report.html") if output is None else Path(output)
    target = output.resolve()
    if target in (source.resolve(), TEMPLATE.resolve()):
        raise ValueError("输出路径不能覆盖输入 JSON 或报告模板")
    if (logo and target == logo.resolve()) or (target.parent == LOGOS.resolve() and target.exists()):
        raise ValueError("输出路径不能覆盖 Logo 素材")
    html = render_html(
        source.read_text(encoding="utf-8-sig"), TEMPLATE.read_text(encoding="utf-8"), logo
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        pending = Path(folder) / "report.html"
        pending.write_bytes(html.encode("utf-8"))
        pending.replace(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="已校验的 result.json 路径")
    parser.add_argument("--logo", type=Path, help="品牌 Logo 图片路径，默认按品牌名匹配内置图标")
    parser.add_argument("-o", "--output", type=Path, help="输出路径，默认写入输入文件同目录的 report.html")
    args = parser.parse_args()
    try:
        output = render_file(args.input, args.output, args.logo)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(output)


if __name__ == "__main__":
    main()
