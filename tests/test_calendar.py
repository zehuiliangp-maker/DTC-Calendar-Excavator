"""Business boundaries, reproducibility and single-file evidence retrieval."""

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/marketing-calendar'
EXAMPLE = ROOT / 'examples/ecoflow-us-2026-07_11/result.json'
sys.path.insert(0, str(SKILL / 'scripts'))

from render import render_file, TEMPLATE
from validate import load_result, validate, VALIDATOR


def sample():
    """An independent storewide holiday sale also includes the new model."""
    dates = dict(start='2027-12-28', end='2028-01-02', refs=['S'])
    product = dict(name='Mini', price='£99', source_id='S', observed_on='2027-12-29')
    offer = dict(category='Gift', title='Free pouch', detail='With a Mini.', source_id='S')
    phase = dict(type='official_launch', **dates, benefits=[offer],
                 products=[dict(kind='standalone', sku='A1', **product)])
    model = dict(id='M', name='Mini', phases=[phase])
    campaign = dict(id='C', name='Holiday', **dates,
                    products=[product, dict(name='Case', price='£12', source_id='S')])
    return dict(
        metadata=dict(schema_version='1.0.0', brand='Studio', market='GB', currency='GBP',
                      timezone='Europe/London', period=dict(start='2027-12-27', end='2028-02-05')),
        campaigns=[campaign], new_releases=[dict(name='Pocket', models=[model])],
        sources=[dict(id='S', kind='Brand', url='https://example.org/launch', excerpt='Mini £99')],
        decisions=[], coverage=dict(status='complete', gaps=[]))


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.c = self.data['campaigns'][0]
        self.m = self.data['new_releases'][0]['models'][0]
        self.phase = self.m['phases'][0]
        self.b = self.phase['benefits'][0]

    def test_schema_and_palette_match_guide(self):
        VALIDATOR.check_schema(VALIDATOR.schema)
        expected = set(VALIDATOR.schema['$defs']['category']['enum'])
        guide = (SKILL / 'guide.md').read_text(encoding='utf-8')
        css = TEMPLATE.read_text(encoding='utf-8')
        colors = dict(re.findall(r'perk-tag\[data-kind="(.+?)"\].*?background:(#[a-f0-9]+)', css))
        self.assertEqual(expected, set(colors))
        self.assertEqual(len(expected), len(set(colors.values())))
        self.assertTrue(all(name in guide for name in expected))

    def test_mixed_catalog_sale_can_include_new_model(self):
        validate(self.data)

    def test_id_conflict_and_repeat_launch(self):
        self.c['id'] = 'M'
        with self.assertRaisesRegex(ValueError, 'ID'):
            validate(self.data)
        self.c.update(id='Other', name='Mini Launch Sale')
        with self.assertRaisesRegex(ValueError, '重复收录'):
            validate(self.data)
        self.c['name'] = 'Introductory offer'
        self.c['products'].pop()
        with self.assertRaisesRegex(ValueError, '重复收录'):
            validate(self.data)

    def test_giveaway_alone_is_not_a_sale(self):
        self.c.update(products=[], benefits=[dict(self.b, category='Giveaway')],
                      name='Early Black Friday Subscription Giveaway')
        with self.assertRaises(ValueError):
            validate(self.data)
        self.c.update(name='Holiday', product_offer=dict(scope='Bags', offer='2 for 1', source_id='S'),
                      discount='2 for 1')
        validate(self.data)

    def test_only_two_phases_in_order(self):
        for phase in ('preview', 'preorder', 'official_launch'):
            self.m['phases'] = [self.phase, dict(self.phase, type=phase)]
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                validate(self.data)
        self.m['phases'] = [dict(type='pre_launch', start='2027-12-23', end='2027-12-30',
                                 refs=['S']), self.phase]
        with self.assertRaisesRegex(ValueError, '重叠'):
            validate(self.data)
        self.m['phases'][0]['end'] = self.phase['start']
        validate(self.data)

    def test_unknown_end_and_later_preorder(self):
        self.phase.update(start='2027-11-23', end=None, type='pre_launch',
                          preorder_start='2027-12-29', price_deadline='2028-02-07')
        self.b['category'] = 'Preorder'
        validate(self.data)
        self.c['benefits'] = [self.b]
        with self.assertRaisesRegex(ValueError, '新品专属'):
            validate(self.data)

    def test_discount_code_is_not_subscription(self):
        self.b.update(category='Subscription', title='X100 updates')
        validate(self.data)
        self.b['title'] = 'Code DG4EDM'
        with self.assertRaisesRegex(ValueError, 'Discount Code'):
            validate(self.data)
        self.b.update(title='5% off', code='DG4EDM')
        with self.assertRaises(ValueError):
            validate(self.data)
        self.b['category'] = 'Discount Code'
        validate(self.data)

    def test_evidence_must_resolve(self):
        for key in ('source_id', 'sku_source_id'):
            product = self.phase['products'][0]
            product[key] = 'missing'
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'missing'):
                validate(self.data)
            product[key] = 'S'

    def test_estimated_round_references_specific_decision(self):
        sale = dict(id='F', start='2027-12-28', end='2027-12-29', timing='estimated', source_id='S')
        self.c.update(flash_sales=[sale], benefits=[dict(self.b, category='Flash Sale')])
        self.c['products'][0]['round_id'] = 'F'
        self.data['decisions'].append(dict(subject='Timer', reason='48 hours from opening.', refs=['S']))
        with self.assertRaisesRegex(ValueError, 'decisions'):
            validate(self.data)
        self.data['decisions'][0]['round_ids'] = ['F']
        validate(self.data)
        self.c['products'][0]['round_id'] = 'OTHER'
        with self.assertRaisesRegex(ValueError, 'round_id'):
            validate(self.data)

    def test_dates_and_nonflash_group_names(self):
        for label in ('Cooling · Nov 19', 'Accessories 2026-11-24', 'Member prices', 'Flash Sale'):
            self.c['products'][0]['label'] = label
            with self.subTest(label=label), self.assertRaises(ValueError):
                validate(self.data)
        self.c['products'][0]['label'] = 'Accessories'
        for start in ('2027-02-29', '2028-01-09', '2028-03-20'):
            self.c['start'] = start
            with self.subTest(start=start), self.assertRaises(ValueError):
                validate(self.data)

    def test_no_annotations_or_extra_sections(self):
        for key, value in [('note', 'debug'), ('html', '<aside>'), ('title', 'Coupon terms'),
                           ('title', 'x' * 57), ('detail', 'Source: S'), ('detail', 'Note [E0084]'),
                           ('detail', '<b>Gift</b>'), ('detail', '<!-- check -->')]:
            self.phase['benefits'] = [{**self.b, key: value}]
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate(self.data)


class Record(HTMLParser):
    """Read static text and serialized data without executing any script."""
    def __init__(self, html):
        super().__init__()
        self.section = None
        self.blocks = {'report-transcript': [], 'result': []}
        self.feed(html)
        self.body = '\n'.join(self.blocks['report-transcript'])
        self.data = json.loads(''.join(self.blocks['result']))

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if props.get('id') in self.blocks:
            self.section = props['id']
            if self.section == 'report-transcript' and 'hidden' not in props:
                raise AssertionError('Transcript is visible')

    def handle_endtag(self, tag):
        if tag in ('article', 'script'):
            self.section = None

    def handle_data(self, data):
        if self.section:
            self.blocks[self.section].append(data)


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / 'result.json'

    def render(self, data):
        self.file.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        return render_file(self.file).read_text(encoding='utf-8')

    def test_ecoflow_reproducible_and_traceable(self):
        report = render_file(EXAMPLE, check=True)
        doc = Record(report.read_text(encoding='utf-8'))
        self.assertEqual(doc.data, load_result(EXAMPLE))
        campaigns = doc.data['campaigns']
        models = [m for s in doc.data['new_releases'] for m in s['models']]
        phases = [p for m in models for p in m['phases']]
        offers = [p for r in campaigns + phases for p in r.get('products', [])]
        self.assertEqual((len(campaigns), len(models), len(offers)), (13, 7, 321))
        self.assertEqual(len(doc.data['sources']), 50)
        self.assertFalse(any('Subscription Giveaway' in c['name'] for c in campaigns))
        for s in doc.data['sources']:
            self.assertIn(s['url'], doc.body)
            self.assertIn(s['excerpt'], doc.body)
        for d in doc.data['decisions']:
            self.assertIn(d['reason'], doc.body)
        for p in offers:
            self.assertIn(p['name'] + ' · ' + p['price'], doc.body)
        for term in ('SKU EFR520G4-H-US', 'RIVER 520 Gen4 · $309', 'Discount Code · DG4EDM',
                     'Preorders opened 2026-11-24', 'Observed 2026-11-19', 'J8-F2', '[G14]'):
            self.assertIn(term, doc.body)

    def test_untrusted_excerpt_cannot_change_html_or_placeholders(self):
        data = sample()
        raw = '</script><script>alert(1)</script></article><aside> & {{BRAND_LOGO}}'
        data['sources'][0]['excerpt'] = raw
        html = self.render(data)
        self.assertNotIn('<script>alert(1)', html)
        doc = Record(html)
        self.assertIn(raw, doc.body)
        self.assertEqual(doc.data, data)

    def test_check_detects_hand_edit(self):
        html = self.render(sample())
        target = self.file.with_name('report.html')
        target.write_text(html + '<!-- added -->', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '不一致'):
            render_file(self.file, check=True)
        self.assertIn('added', target.read_text(encoding='utf-8'))

    def test_bad_input_does_not_replace_report(self):
        html = self.render(sample())
        for invalid in ('{"a":0,"a":1}', '{"amount":NaN}', '{}'):
            self.file.write_text(invalid, encoding='utf-8')
            with self.assertRaises(ValueError):
                render_file(self.file)
        self.assertEqual(self.file.with_name('report.html').read_text(encoding='utf-8'), html)

    def test_crossyear_and_empty_calendar(self):
        data = sample()
        data.update(campaigns=[], new_releases=[], sources=[],
                    coverage=dict(status='unavailable', gaps=['No captures']))
        html = self.render(data)
        self.assertIn('data-month-days="31,31,29"', html)
        self.assertIn('No captures', Record(html).body)
        self.assertNotIn('data:image/', html)
