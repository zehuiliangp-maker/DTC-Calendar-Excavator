"""检查日历的结构、活动归属、档期、报价和证据引用。"""

import argparse
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from jsonschema import Draft202012Validator, FormatChecker


SCHEMA = Path(__file__).resolve().parents[1] / 'schemas' / 'result.schema.json'
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_text(encoding='utf-8')),
                                  format_checker=FormatChecker())
DATE_LABEL = re.compile(
    r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b'
    r'|\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b', re.I)
COMMENT = re.compile(
    r'<[!/?a-z][^>]*>|https?://|\[\w+\d+\]|\bcoupon terms\b'
    r'|^\s*(?:notes?|sources?|evidence|analysis|rationale)\s*[:：]', re.I)
VISIBLE = {'brand', 'name', 'specs', 'value', 'qualifier', 'discount', 'featured_offer', 'title',
           'detail', 'label', 'price', 'condition', 'sku'}


def _unique(values, label):
    seen = set()
    for value in values:
        if value in seen:
            raise ValueError(f'{label} 重复 {value}')
        seen.add(value)
    return seen


def _object(pairs):
    _unique((key for key, _ in pairs), 'JSON 字段')
    return dict(pairs)


def _invalid(number):
    raise ValueError(f'无效 JSON 数值 {number}')


def _walk(node, path, sources):
    if isinstance(node, list):
        for i, item in enumerate(node):
            _walk(item, f'{path}[{i}]', sources)
    if not isinstance(node, dict):
        return
    for first, last in [('start', 'end'), ('redeem_start', 'redeem_end')]:
        if node.get(first) and node.get(last) and node[first] > node[last]:
            raise ValueError(f'{path}.{first} 晚于 {last}')
    for key, value in node.items():
        location = f'{path}.{key}'
        if key in ('source_id', 'sku_source_id', 'refs'):
            for ref in value if key == 'refs' else [value]:
                if ref not in sources:
                    raise ValueError(f'{location} 引用了不存在的来源 {ref}')
        if key in VISIBLE and not path.startswith('sources'):
            for text in value if key == 'specs' else [value]:
                if (COMMENT.search(text) or '\n' in text
                        or text.strip().casefold() in {'member prices', 'member price', 'member offer'}):
                    raise ValueError(f'{location} 只填展示内容，去掉标记、注释和来源')
        _walk(value, location, sources)


def _benefits(record, context):
    categories = []
    for item in record.get('benefits', []):
        category = item['category']
        categories.append(category)
        if context == 'campaign' and category in ('Reservation', 'Preorder', 'Redemption'):
            raise ValueError(f"{record['id']} 新品专属权益 {category} 应移至对应新品")
        if context == 'official_launch' and category in ('Reservation', 'Preorder'):
            raise ValueError(f'{category} 属于 Pre-Launch')
        if category == 'Subscription' and re.search(
                r'\b(?i:code)\s*:?\s+[A-Z0-9_-]{3,}\b',
                item['title'] + ' ' + item['detail']):
            raise ValueError('请核对 Subscription 标题中的代码，具体优惠码用 Discount Code')
    if categories.count('Flash Sale') > 1:
        raise ValueError('同场 Flash Sale 合为一条权益，轮次分开记录')
    return categories


def _campaign(c, decisions):
    categories = _benefits(c, 'campaign')
    rounds = c.get('flash_sales', [])
    ids = {w['id'] for w in rounds}
    if rounds and 'Flash Sale' not in categories:
        raise ValueError(f"{c['id']} 缺少 Flash Sale 权益")
    for row in [*rounds, *c.get('subcampaigns', [])]:
        if row['start'] < c['start'] or (c['end'] and (row['end'] or row['start']) > c['end']):
            raise ValueError(f"{c['id']} 子活动或秒杀超出主活动档期")
    for window in rounds:
        if window['timing'] != 'published' and window['source_id'] not in decisions.get(window['id'], set()):
            raise ValueError(f"{window['id']} 推算日期需要 decisions 说明依据")
    for item in c.get('products', []):
        label = item.get('label', '')
        if 'round_id' in item and (label or item['round_id'] not in ids):
            raise ValueError(f"{c['id']} 秒杀报价只填本场的 round_id，不另填 label")
        if (DATE_LABEL.search(label) or label.casefold().startswith('flash sale')
                or DATE_LABEL.search(item.get('condition', ''))):
            raise ValueError(f"{c['id']} 商品分组和门槛不放日期、会员价标题或秒杀标签")


def _extent(row):
    # Check known observations without supplying a fictional closing date.
    if row['end']:
        return row['end']
    days = [row['start'], row.get('preorder_start', ''), row.get('price_deadline', '')]
    days.extend(p.get('observed_on', '') for p in row.get('products', []))
    return max(days)


def _intersects(row, period):
    return row['start'] <= _extent(period) and _extent(row) >= period['start']


def _identity(name):
    return ' '.join(name.casefold().split())


def _duplicate(c, phase, series, model):
    # A storewide sale may independently list one of the new products.
    names = {_identity(series), _identity(model['name'])}
    name = re.sub(r' (?:official launch|launch|pre-?order|pre-?launch)(?: sale)?$', '',
                  _identity(c['name']))
    if name in names:
        return True
    def offer(product):
        return (_identity(product['name']), product['price'], product['source_id'])
    release = {offer(x) for x in phase.get('products', [])}
    sale = {offer(x) for x in c.get('products', [])}
    return bool(sale) and sale <= release and c['start'] == phase['start']


def validate(data):
    error = next(VALIDATOR.iter_errors(data), None)
    if error:
        raise ValueError(f'{error.json_path} {error.message}')
    meta = data['metadata']
    try:
        ZoneInfo(meta['timezone'])
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError(f"未知时区 {meta['timezone']}") from None
    sources = _unique((s['id'] for s in data['sources']), '来源 ID')
    for key, value in data.items():
        _walk(value, key, sources)
    if data['coverage']['status'] != 'complete' and not data['coverage']['gaps']:
        raise ValueError('请在 coverage.gaps 说明未覆盖的内容')

    period = meta['period']
    models = [(s['name'], m) for s in data['new_releases'] for m in s['models']]
    campaigns = data['campaigns']
    _unique([c['id'] for c in campaigns] + [m['id'] for _, m in models], '跨活动 ID')
    _unique((_identity(m['name']) for _, m in models), '新品型号')
    _unique(((_identity(c['name']), c['start'], c['end']) for c in campaigns), '促销场次')
    rounds = _unique((w['id'] for c in campaigns for w in c.get('flash_sales', [])), '秒杀轮次')
    decisions = {}
    for decision in data['decisions']:
        for key in decision.get('round_ids', []):
            if key not in rounds:
                raise ValueError(f'判断引用了不存在的秒杀轮次 {key}')
            decisions.setdefault(key, set()).update(decision['refs'])
    for c in campaigns:
        if not _intersects(c, period):
            raise ValueError(f"{c['id']} 与调研期不相交")
        _campaign(c, decisions)
    for series, model in models:
        phases = model['phases']
        if len(phases) == 2:
            before, after = phases
            if (before['type'], after['type']) != ('pre_launch', 'official_launch'):
                raise ValueError(f"{model['id']} 两阶段应依次为 Pre-Launch 和 Official Launch")
            if (before['end'] or before.get('preorder_start') or before['start']) > after['start']:
                raise ValueError(f"{model['id']} 预热与正式开售日期重叠")
        if not any(_intersects(p, period) for p in phases):
            raise ValueError(f"{model['id']} 新品阶段与调研期不相交")
        for phase in phases:
            _benefits(phase, phase['type'])
            preorder = phase.get('preorder_start')
            if preorder and (phase['type'] != 'pre_launch' or preorder < phase['start']
                             or preorder > (phase['end'] or preorder)
                             or preorder > phase.get('price_deadline', preorder)):
                raise ValueError(f"{model['id']} 预购时间与阶段或优惠期不符")
            for c in campaigns:
                if _intersects(phase, c) and _duplicate(c, phase, series, model):
                    raise ValueError(f"{c['id']} 与 {model['id']} 重复收录同一活动")


def load_result(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'),
                      object_pairs_hook=_object, parse_constant=_invalid)
    validate(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    try:
        load_result(args.input)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f'OK {args.input}')


if __name__ == '__main__':
    main()
