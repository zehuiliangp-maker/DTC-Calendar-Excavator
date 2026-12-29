"""将已按结果规范和跨记录指南校验的 result.json 渲染为离线 HTML。"""

import argparse
from base64 import b64encode
from calendar import monthrange
from datetime import date
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Optional


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "report-template.html"
LOGOS = TEMPLATE.parent / "logos"
IMAGE_TYPES = {
    ".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".webp": "image/webp",
}
MARKER = "{{RESULT_JSON}}"
LOGO_MARKER = "{{BRAND_LOGO}}"
MONTH_MARKER = "{{MONTH_DAYS}}"
GITHUB_PROFILE = "https://github.com/zehuiliangp-maker"
FOOTER_LINKS = {
    "{{REPOSITORY_URL}}": f"{GITHUB_PROFILE}/DTC-Calendar-Excavator",
    "{{PROFILE_URL}}": GITHUB_PROFILE,
}
SCHEMA_VERSION = "0.9.0-draft"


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
    if meta.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"metadata.schema_version 必须为 {SCHEMA_VERSION}，请先迁移旧版数据")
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

    # 整份 JSON 都会嵌入 HTML，必须拒绝已移除的字段。
    arrays = ("campaigns", "new_releases", "evidence", "decisions")
    if set(data) != {"metadata", *arrays, "coverage"}:
        raise ValueError("顶层字段与当前版本不符，请先校验或迁移数据")
    for key in arrays:
        rows = data.get(key)
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} 必须是对象数组")
    coverage = data.get("coverage")
    if (not isinstance(coverage, dict) or set(coverage) != {"wayback"}
            or not isinstance(coverage["wayback"], dict)):
        raise ValueError("coverage 必须且仅能包含 wayback 对象")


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


def _month_days(period: dict) -> str:
    """按自然月给两条时间轴提供列数，首尾月仍保留调研期以外的日期。"""
    start, end = (date.fromisoformat(period[key]) for key in ("start", "end"))
    first = start.year * 12 + start.month - 1
    last = end.year * 12 + end.month - 1
    return ",".join(str(monthrange(i // 12, i % 12 + 1)[1]) for i in range(first, last + 1))


def render_html(result_json: str, template: str, logo: Optional[Path] = None) -> str:
    """只替换一次数据占位符，保留原始 JSON 中的数值精度和字段顺序。"""
    for marker in (MARKER, LOGO_MARKER, MONTH_MARKER, *FOOTER_LINKS):
        if template.count(marker) != 1:
            raise ValueError(f"模板中必须恰好有一个 {marker}")
    data = json.loads(result_json, object_pairs_hook=_object, parse_constant=_invalid_number)
    _check_input(data)
    # HTML 解析器也会识别 application/json 内的结束标签。用 JSON 转义保留原文。
    safe = result_json.strip().translate(str.maketrans({
        "<": r"\u003c", ">": r"\u003e", "&": r"\u0026",
    }))
    uri = _logo_uri(data["metadata"]["brand"], logo)
    # 最后嵌入 JSON，避免改写原始字段中出现的同名占位符。
    template = template.replace(MONTH_MARKER, _month_days(data["metadata"]["period"]))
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
