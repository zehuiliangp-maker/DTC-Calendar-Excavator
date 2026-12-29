"""校验 result.json 并用固定 V4 模板生成自包含的离线报告。"""

import argparse
from base64 import b64encode
from calendar import monthrange
from datetime import date
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from typing import Optional

from transcript import transcript
from validate import load_result


TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "report-template.html"
LOGOS = TEMPLATE.parent / "logos"
PRODUCTS = TEMPLATE.parent / "products"
IMAGE_TYPES = {
    ".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".webp": "image/webp",
}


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
    return _image_uri(logo)


def _image_uri(path: Path) -> str:
    mime = IMAGE_TYPES.get(path.suffix.lower())
    if not mime:
        raise ValueError("Logo 仅支持 PNG、SVG、JPEG 或 WebP 图片")
    image = path.read_bytes()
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


def _product_profiles(meta):
    """Match trusted local assets by market and model, never by report-local IDs."""
    catalog = json.loads((PRODUCTS / "catalog.json").read_text(encoding="utf-8"))
    return {
        row["name"].casefold(): row for row in catalog
        if all(row[k].casefold() == meta[k].strip().casefold() for k in ("brand", "market"))
    }


def _assets(data):
    profiles = _product_profiles(data['metadata'])
    assets = {}
    for series in data['new_releases']:
        for model in series['models']:
            profile = profiles.get(model['name'].casefold())
            if profile and profile.get('image'):
                assets[model['id']] = {
                    'image': _image_uri(PRODUCTS / profile['image']),
                    'fit': profile.get('fit')
                }
    return assets


def _json_block(data):
    # In raw script text even a quoted closing tag would terminate the element.
    return json.dumps(data, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).replace('<', r'\u003c')


def render_file(source, output=None, logo=None, check=False):
    source = Path(source)
    target = Path(output) if output else source.with_name('report.html')
    if target.resolve() == source.resolve() or target.suffix.lower() not in {'.html', '.htm'}:
        raise ValueError('输出应为独立的 HTML 文件')
    if target.resolve() == TEMPLATE.resolve():
        raise ValueError('不能覆盖模板')
    data = load_result(source)
    meta = data['metadata']
    fields = {
        'BRAND_LOGO': _logo_uri(meta['brand'], logo),
        'MONTH_DAYS': _month_days(meta['period']),
        'TRANSCRIPT': transcript(data),
        'RESULT_JSON': _json_block(data),
        'RELEASE_VIEW': _json_block(_assets(data)),
    }
    # Substitute once so a token in a source excerpt remains literal.
    def replace(match):
        return fields.pop(match[1])

    template = TEMPLATE.read_text(encoding='utf-8')
    html = re.sub(r'\{\{([A-Z_]+)\}\}', replace, template)
    if fields:
        raise ValueError('模板缺少必要字段')
    if check:
        if target.read_text(encoding='utf-8') != html:
            raise ValueError('报告与数据或固定模板不一致，请重新生成')
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as fp:
        temp = Path(fp.name)
        try:
            fp.write(html.encode('utf-8'))
            fp.close()
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='result.json 路径')
    parser.add_argument('--logo', type=Path, help='可选本地品牌图标')
    parser.add_argument('-o', '--output', type=Path, help='默认写入输入文件同目录的 report.html')
    parser.add_argument('--check', action='store_true', help='只比对已有报告和生成结果')
    args = parser.parse_args()
    try:
        output = render_file(args.input, args.output, args.logo, args.check)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(output)


if __name__ == '__main__':
    main()
