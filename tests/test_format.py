"""CV Profile 2.0 interoperability fixtures. SPDX-License-Identifier: 0BSD."""
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from validate import load, validate, label, LIMIT


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.data = load(ROOT / 'examples' / 'retail.json')
        self.p = self.data['profile']
        self.row, self.brief, self.private, self.draft = self.p['rows']
        self.lead, self.mentor = self.p['variants']

    def invalid(self, reason='schema'):
        with self.assertRaisesRegex(ValueError, '^' + reason + '$'):
            validate(self.data)

    def test_examples(self):
        for file in sorted((ROOT / 'examples').glob('*.json')):
            with self.subTest(file=file.name):
                doc = load(file)
                validate(json.loads(json.dumps(doc)))

    def test_documented_example(self):
        md = (ROOT / 'SPECIFICATION.md').read_text(encoding='utf-8')
        snippet = md.split('```json\n')[1].split('```')[0]
        self.assertEqual(json.loads(snippet), load(ROOT / 'examples/minimal.json'))

    def test_extensions(self):
        doc = load(ROOT / 'examples/extensions.json')
        self.assertIn('org.example.transfer', doc)
        self.assertIn('org.example.language', doc['profile'])
        self.assertIn('org.example.note', doc['profile']['variants'][0])

    def test_visible_examples(self):
        # Expected membership for the two variants, independent of presentation.
        visible = [r for r in self.p['rows'] if not (r['private'] or r['check'])]
        self.assertEqual([r['uid'] for r in visible], ['shop', 'cafe'])
        for v, key in [(self.lead, 'shop'), (self.mentor, 'training')]:
            self.assertEqual(v['picks'], [key])
        self.assertEqual(len(self.p['rows']), 4)

    def test_wrong_version(self):
        for value in (1, 3, '2', '2.0', True):
            self.data['version'] = value
            self.invalid()

    def test_wrong_format(self):
        self.data['format'] = 'resume'
        self.invalid()

    def test_no_variants(self):
        self.p['variants'] = []
        self.invalid()

    def test_active_reference(self):
        self.p['activeVariant'] = 'shop'
        self.invalid('active-variant')

    def test_duplicate_across_types(self):
        self.lead['id'] = 'training'
        self.invalid('duplicate-id')

    def test_bad_ids(self):
        for key in ('', 'a' * 81, 'a/b', 'ab\n', 'проект'):
            self.row['uid'] = key
            self.invalid()

    def test_private_or_unchecked(self):
        for key in ('hidden', 'draft', 'missing', 'cafe'):
            self.lead['picks'] = [key]
            self.invalid('unavailable-pick')
        self.row['private'] = True
        self.lead['picks'] = []
        self.invalid('unavailable-pick')

    def test_duplicate_pick(self):
        self.lead['picks'] = ['shop', 'shop']
        self.invalid()

    def test_bad_order(self):
        self.mentor['order'] = ['shop', 'cafe']
        self.invalid('incomplete-order')
        self.mentor['order'] = ['shop', 'cafe', 'draft', 'missing']
        self.invalid('incomplete-order')
        self.mentor['order'] = []
        validate(self.data)

    def test_dates(self):
        period = self.brief['period']
        period['end']['year'] = 2019
        self.invalid('period-order')
        period['end']['year'] = 2020
        self.brief['when'] = '2020'
        validate(self.data)
        period['start']['month'] = 5
        period['end']['month'] = 4
        self.invalid('period-order')
        period['end']['month'] = 7
        self.brief['when'] = 'Май 2020 — июль 2020'
        validate(self.data)

    def test_partial_date(self):
        self.brief['period']['end']['month'] = 2
        self.assertEqual(label(self.brief['period']), '2020 — февраль 2022')
        self.invalid('period-label')

    def test_bad_month(self):
        self.row['period']['start']['month'] = 13
        self.invalid()

    def test_current_end(self):
        self.row['period']['end'] = {'year': 2026, 'month': None}
        self.invalid()

    def test_nonblank(self):
        self.row['achievements'][0]['text'] = ' \t'
        self.invalid()

    def test_privacy_boolean(self):
        self.row['private'] = 0
        self.invalid()

    def test_photo(self):
        for photo in ('https://example.org/picture.jpg', 'data:image/png;base64,abc', None):
            self.p['photo'] = photo
            self.invalid()

    def test_rank(self):
        self.row['rank'] = {'first': 9007199254740991}
        validate(self.data)
        self.row['rank']['first'] += 1
        self.invalid()

    def test_extension_numbers(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "fixture"
            s = json.dumps(self.data)
            for value in ("9007199254740993", "1e400", "0.123456789123456789", "1e-500"):
                file.write_text('{"extra":' + value + ',' + s[1:], encoding="utf-8")
                with self.assertRaises(ValueError):
                    load(file)
            file.write_text('{"extra":"9007199254740993",' + s[1:], encoding="utf-8")
            self.assertEqual(load(file)["extra"], "9007199254740993")

    def test_nested_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "fixture"
            file.write_text('{"x":{"a":1,"a":2}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate-key"):
                load(file)

    def test_formatted_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "fixture"
            file.write_text(json.dumps(self.data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            with patch("validate.LIMIT", file.stat().st_size):
                with self.assertRaisesRegex(ValueError, "output-size"):
                    load(file)

    def test_input(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'fixture'
            for raw in (b'{"version":2,"version":2}', b'{"value":NaN}', b'\xff', b'\xef\xbb\xbf{}'):
                file.write_bytes(raw)
                with self.assertRaises(ValueError):
                    load(file)
            with file.open('wb') as stream:
                stream.truncate(LIMIT + 1)
            with self.assertRaisesRegex(ValueError, 'size'):
                load(file)


if __name__ == '__main__':
    unittest.main()
