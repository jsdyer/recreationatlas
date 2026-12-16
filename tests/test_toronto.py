import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from toronto_dropin import parse_schedule

class TorontoSourceTests(unittest.TestCase):
    def setUp(self):
        venue = dict.fromkeys(('Street No', 'Street No Suffix', 'Street Name', 'Street Type', 'Street Direction', 'District'), 'None')
        venue.update({'Location ID': '22', 'Location Name': 'Test pool'})
        self.venue = venue
        self.row = {'Section': 'Swim - Drop-In', 'Start Hour': '10', 'Start Minute': '5', 'End Hour': '12', 'End Min': '0', 'Location ID': '22', 'Course Title': 'Lane Swim', 'First Date': '2026-12-01', 'Last Date': '2026-12-13', 'DayOftheWeek': 'Wednesday', 'Age Min': '12','Age Max':'None', 'Course_ID':'12345'}

    def test_recurrence_respects_weekday_and_source_range(self):
        row, venue = self.row, self.venue
        result = parse_schedule([row, row], [venue])
        self.assertEqual(list(result['days']), ['2026-12-02', '2026-12-09'])
        self.assertEqual(result['days']['2026-12-02'], [(605,720,'22','Swim','Lane Swim','12','','12345')])
        with self.assertRaises(ValueError):
            parse_schedule([{**row, 'End Hour':'8'}], [venue])

    def test_locations_stay_with_courses_when_exports_are_renumbered(self):
        locations = [{**self.venue, '_id':'1', 'Location ID':'23', 'Location Name':'Other pool'},
                     {**self.venue, '_id':'2'}]
        rows = [{**self.row, '_id':'1'}, {**self.row, '_id':'2', 'Course_ID':'12346'}]
        result = parse_schedule(rows, locations)
        self.assertEqual(result['venues'], {'22':['Test pool', '', '']})
        self.assertEqual(len(result['days']['2026-12-02']), 2)
        self.assertEqual(parse_schedule(rows, [{**self.venue, '_id':'1'}]), result)

    def test_ambiguous_or_unmatched_locations_stop_publication(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate Toronto Location ID'):
            parse_schedule([self.row], [self.venue, {**self.venue, 'Location ID':' 22 ', 'Location Name':'Other pool'}])
        for bad in ('', '  ', None, 'None', 'null'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'Missing Toronto Location ID'):
                parse_schedule([self.row], [self.venue, {**self.venue, 'Location ID':bad}])
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'Missing Toronto Location ID'):
                parse_schedule([{**self.row, 'Location ID':bad}], [self.venue])
        with self.assertRaisesRegex(ValueError, 'Unknown Toronto Location ID'):
            parse_schedule([{**self.row, 'Location ID':'23'}], [self.venue])
