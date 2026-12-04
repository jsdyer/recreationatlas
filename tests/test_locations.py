import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from locations import attach, pack


class LocationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.data = self.folder / 'a.json'
        self.data.write_text('[{"t":"A"},{"t":"B"}]')
        (self.folder / 'index.json').write_text('{"groups":[{"file":"a.json"}]}')
        pack(self.folder, {'a.json': [[49, -123, 'POLYGON'], None]})

    def test_build_pins_only_the_record_with_a_point(self):
        attach(self.folder)
        a, b = json.loads(self.data.read_text())
        self.assertEqual(a['point'], [49, -123])
        self.assertEqual(a['geometry'], 'POLYGON')
        self.assertNotIn('point', b)
        self.assertFalse((self.folder / 'locations').exists())

    def test_reordered_inventory_fails_closed(self):
        self.data.write_text('[{"t":"B"},{"t":"A"}]')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            attach(self.folder)

    def test_missing_location_group_stops_publication(self):
        (self.folder / 'locations/a.json.gz').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing location'):
            attach(self.folder)
