import json
from datetime import datetime, timedelta
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from prices import refresh, sources, OUTPUT, published_counts, TABLES

class PriceTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.addCleanup(self.storage.cleanup)
        self.folder = Path(self.storage.name)
        tables = json.loads((OUTPUT/'status.json').read_text())['tables']
        self.files = {k:(OUTPUT/t['history'][0]['csv']).read_bytes() for k,t in tables.items()}
        self.clock = datetime.fromisoformat(tables['ice']['history'][0]['capturedAt'])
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
