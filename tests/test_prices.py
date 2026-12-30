import hashlib
import json
import shutil
from datetime import datetime, timedelta
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from prices import refresh, sources, OUTPUT, published_counts, TABLES, parse, dump
from price_page import version_prices, publish_ski_history


class PricePageTests(unittest.TestCase):
    def test_red_correction_in_staging_and_bookmarked_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'prices'
            shutil.copytree(OUTPUT, archive)
            raw = json.loads((OUTPUT/'status.json').read_text())
            publish_ski_history(archive, json.loads((archive/'status.json').read_text()))
            result = json.loads((archive/'status.json').read_text())
            prior = raw['tables']['ski']['history']
            published = result['tables']['ski']['history']
            self.assertEqual(prior[5:], published[5:])
            for original, edited in zip(prior[:5], published[:5]):
                self.assertIn('RED Mountain', edited['correction'])
                self.assertEqual(edited['originalSha256'], original['sha256'])
                self.assertEqual(edited['rows'], original['rows'] - 1)
                csv = (archive / edited['csv']).read_bytes()
                payload = (archive / edited['file']).read_bytes()
                self.assertEqual(csv, (archive / original['csv']).read_bytes())
                self.assertEqual(payload, (archive / original['file']).read_bytes())
                self.assertEqual(hashlib.sha256(csv).hexdigest(), edited['sha256'])
                self.assertEqual(hashlib.sha256(edited['season'].encode()+payload).hexdigest(), edited['digest'])
                self.assertNotIn(b'RED Mountain', csv)
                rows = json.loads((OUTPUT / original['file']).read_bytes())
                self.assertEqual(json.loads(payload), [r for r in rows if r['hill'] != 'RED Mountain Resort'])
                self.assertEqual(payload, dump(parse('ski', csv, edited['season'], datetime.fromisoformat(edited['capturedAt']).date())))
            hills = json.loads((archive / published[5]['file']).read_text())
            self.assertEqual(len(hills), 82)
            self.assertEqual({r['hill']:(r['adult_day_lowest_posted_cad'],r['adult_day_highest_posted_cad'])
                              for r in hills if r['hill'] in ('RED Mountain Resort','Whistler Blackcomb')},
                             {'RED Mountain Resort':(109.1,198),'Whistler Blackcomb':(218,367)})

    def test_new_table_or_model_invalidates_cached_controller(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'prices'
            shutil.copytree(OUTPUT.parents[1] / 'prices', folder)
            status = Path(tmp) / 'data/prices/status.json'
            status.parent.mkdir(parents=True)
            status.write_text('first edition')
            script = folder / 'prices.mjs'
            template = script.read_text()
            page = (folder / 'index.html').read_text()
            def build():
                script.write_text(template)
                return version_prices(folder, page)
            first = build()
            self.assertEqual(first, build())
            self.assertIn('prices.css?v=', first)
            self.assertIn('prices.mjs?v=', first)
            self.assertIn('model.mjs?v=', script.read_text())
            self.assertIn('status.json?v=', script.read_text())
            status.write_text('second edition')
            second = build()
            self.assertNotEqual(first, second)
            (folder / 'model.mjs').write_text('// changed')
            self.assertNotEqual(second, build())

class PriceTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.addCleanup(self.storage.cleanup)
        self.folder = Path(self.storage.name)
        tables = json.loads((OUTPUT/'status.json').read_text())['tables']
        self.files = {k:(OUTPUT/t['history'][0]['csv']).read_bytes() for k,t in tables.items()}
        self.clock = max(datetime.fromisoformat(t['history'][0]['capturedAt']) for t in tables.values())
        self.first = refresh(self.files, sources(), self.clock, self.folder)

    def test_reorder_and_new_venue(self):
        header, *rows = self.files['ice'].splitlines()
        self.files['ice'] = b'\n'.join([header,*reversed(rows)])
        unchanged = refresh(self.files,sources(),self.clock+timedelta(days=1),self.folder)
        self.assertEqual(unchanged['history'], self.first['history'])
        self.files['ice'] += b'\n'+b'New test town,'+rows[0].split(b',',1)[1]
        more = refresh(self.files,sources(),self.clock+timedelta(days=2),self.folder)
        self.assertEqual(more['rows'], self.first['rows']+1)
        self.assertEqual(len(more['tables']['ice']['history']), 2)
        self.assertEqual(len(more['tables']['ski']['history']), 1)
        self.assertTrue((self.folder/self.first['tables']['ice']['csv']).exists())

    def test_no_partial_publication(self):
        before=(self.folder/'status.json').read_bytes()
        for malformed in [b'',b'html',b'\n'.join(self.files['ski'].splitlines()[:4]),
                          self.files['ski']+b'\n'+self.files['ski'].splitlines()[1]]:
            with self.assertRaises(ValueError):
                refresh(dict(self.files,ski=malformed),sources(),self.clock+timedelta(days=2),self.folder)
            self.assertEqual((self.folder/'status.json').read_bytes(),before)
    def test_one_missing_row_protects_archive(self):
        counts = {key: t['rows'] for key, t in self.first['tables'].items()}
        markup = ''.join(f'<tr><td><a href="#{TABLES[k][1]}">Title</a></td><td>{n}</td></tr>'
                         for k, n in counts.items())
        self.assertEqual(published_counts(markup), counts)
        with self.assertRaises(ValueError):
            published_counts(markup.replace('youth-ice-rates', 'missing'))
        self.files['ice'] = b'\n'.join(self.files['ice'].splitlines()[:-1])
        with self.assertRaisesRegex(ValueError, 'row count'):
            refresh(self.files, sources(), self.clock, self.folder, expected=counts)
        self.assertEqual(json.loads((self.folder/'status.json').read_text()), self.first)

    def test_verified_season_links(self):
        urls=sources()
        markup=''.join(f'<a href="{url}">' for url in urls.values())
        self.assertEqual(sources(markup),urls)
        future=urls['ski'].replace('2026-27','2027-28')
        self.assertEqual(sources(markup+f'<a href="{future}">')['ski'],future)
        with self.assertRaises(ValueError):
            sources(markup.replace('ice.meadowtrove.com','example.com'))

    def test_new_tables_are_validated_together(self):
        before=(self.folder/'status.json').read_bytes()
        for key, old, new in [
                ('history', b',posted,', b',confirmed,'),
                ('history', b'2027-01-01', b'2027-02-30'),
                ('history', b',adult_prime,', b',prime,'),
                ('rentals', b',extra,', b',estimate,'),
                ('snowshoes', b',not stated,', b',free,')]:
            changed = self.files[key].replace(old, new, 1)
            self.assertNotEqual(changed, self.files[key])
            with self.subTest(key=key, new=new), self.assertRaises(ValueError):
                refresh({**self.files,key:changed}, sources(), self.clock, self.folder)
            self.assertEqual((self.folder/'status.json').read_bytes(),before)
        repeated = self.files['history'] + b'\n' + self.files['history'].splitlines()[1]
        with self.assertRaisesRegex(ValueError,'duplicate'):
            refresh(dict(self.files, history=repeated), sources(), self.clock, self.folder)
        self.assertEqual((self.folder/'status.json').read_bytes(),before)

    @patch('prices.get')
    def test_expanded_ice_history_needs_matching_detail_counts_and_all_old_keys(self, get):
        data = self.files['history']
        header, first, *rest = data.splitlines()
        new = b'New Location,' + first.split(b',', 1)[1]
        counts = {key: t['rows'] for key, t in self.first['tables'].items()}
        prior = json.loads((self.folder / self.first['tables']['history']['file']).read_text())
        towns = len({(r['place'],r['province']) for r in prior})
        def verify(rows, places, records):
            get.return_value = (f'<a href="/data/canada-ice-price-history.csv">CSV</a>: {rows} prices from {places} towns').encode()
            return refresh({**self.files, 'history': b'\n'.join(records)}, sources(), self.clock,
                           self.folder, expected=counts)
        expanded = [header, first, *rest, new]
        with self.assertRaisesRegex(ValueError, 'town count'):
            verify(len(prior)+1, towns, expanded)
        with self.assertRaisesRegex(ValueError, 'row or town'):
            verify(len(prior)+2, towns+1, expanded)
        with self.assertRaisesRegex(ValueError, 'missing earlier'):
            verify(len(prior)+1, towns+2, [header, *rest, new, b'Other '+new])
        with self.assertRaisesRegex(ValueError, 'publisher index'):
            verify(len(prior)-1, towns, [header, *rest])
        self.assertEqual(json.loads((self.folder/'status.json').read_text()), self.first)
        result = verify(len(prior)+1, towns+1, [header, *reversed(expanded[1:])])
        self.assertEqual(result['tables']['history']['rows'], len(prior)+1)

    def test_ice_archive_and_fee_years_have_distinct_meanings(self):
        history=self.first['tables']['history']
        self.assertEqual(history['season'], 'multi-year')
        self.assertTrue(history['source'].endswith('canada-ice-price-history.csv'))
        fees = json.loads((self.folder/history['file']).read_text())
        self.assertTrue(any(r['fee_year']>history['date'][:4] for r in fees))
        self.assertTrue(any(r['status']=='proposed' for r in fees))
        self.assertTrue(any(not r['starts_on'] for r in fees))
        self.assertLessEqual(history['latest'], self.clock.date().isoformat())
        self.assertEqual(len(history['history']),1)

    def test_unversioned_csv_requires_exact_match(self):
        markup=''.join(f'<a href="{url}">' for url in sources().values())
        for url in ['canada-ice-price-history-2027.csv', 'canada-ice-price-history.csv?other']:
            with self.assertRaisesRegex(ValueError, 'multi-year'):
                sources(markup.replace('canada-ice-price-history.csv',url))
