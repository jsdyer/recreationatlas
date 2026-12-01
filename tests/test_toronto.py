import unittest
from toronto_dropin import parse_schedule

class TorontoSourceTests(unittest.TestCase):
    def test_recurrence_respects_weekday_and_source_range(self):
        venue = dict.fromkeys(('Street No', 'Street No Suffix', 'Street Name', 'Street Type', 'Street Direction', 'District'), 'None')
        venue.update({'Location ID': '22', 'Location Name': 'Test pool'})
        row = {'Section': 'Swim - Drop-In', 'Start Hour': '10', 'Start Minute': '5', 'End Hour': '12', 'End Min': '0', 'Location ID': '22', 'Course Title': 'Lane Swim', 'First Date': '2026-12-01', 'Last Date': '2026-12-13', 'DayOftheWeek': 'Wednesday', 'Age Min': '12','Age Max':'None', 'Course_ID':'12345'}
        result = parse_schedule([row, row], [venue])
        self.assertEqual(list(result['days']), ['2026-12-02', '2026-12-09'])
        self.assertEqual(result['days']['2026-12-02'], [(605,720,'22','Swim','Lane Swim','12','','12345')])
        with self.assertRaises(ValueError):
            parse_schedule([{**row, 'End Hour':'8'}], [venue])
