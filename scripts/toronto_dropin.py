"""Build the Toronto swim and skate schedule from the city's paired CSV resources."""
import csv
from datetime import date, datetime, timedelta, timezone
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=registered-programs-and-drop-in-courses-offering'
OUTPUT = ROOT / 'schedules' / 'toronto.json'
SECTIONS = {'Swim - Drop-In': 'Swim', 'Skate - Drop-In': 'Skate'}
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def download(url):
    with urlopen(Request(url, headers={'User-Agent': 'CoolCode Recreation Atlas'}), timeout=60) as response:
        return response.read()


def clean(value):
    return '' if value in (None, 'None') else value.strip()


def location_id(row):
    # CKAN's _id numbers rows independently in each export.
    key = clean(row.get('Location ID'))
    if not key or key.casefold() in ('none', 'null'):
        raise ValueError('Missing Toronto Location ID')
    return key


def minutes(hour, minute):
    h, m = int(hour), int(minute)
    if not 0 <= h <= 24 or not 0 <= m < 60 or (h == 24 and m):
        raise ValueError('Invalid time in Toronto schedule')
    return h * 60 + m


def parse_schedule(courses, locations):
    venues = {}
    for loc in locations:
        key = location_id(loc)
        if key in venues:
            raise ValueError(f'Duplicate Toronto Location ID {key}')
        address = ' '.join(filter(None, [clean(loc[k]) for k in ('Street No', 'Street No Suffix', 'Street Name', 'Street Type', 'Street Direction')]))
        venues[key] = [loc['Location Name'], address, clean(loc['District'])]
    used, days = {}, {}
    for row in courses:
        category = SECTIONS.get(row['Section'])
        if category is None:
            continue
        venue = location_id(row)
        if venue not in venues:
            raise ValueError(f'Unknown Toronto Location ID {venue} on a drop-in course')
        used[venue] = venues[venue]
        start = minutes(row['Start Hour'], row['Start Minute'])
        end = minutes(row['End Hour'], row['End Min'])
        first = date.fromisoformat(row['First Date'])
        last = date.fromisoformat(row['Last Date'])
        if end <= start or last < first or last - first > timedelta(days=730):
            raise ValueError('Unexpected interval in Toronto schedule')
        weekday = WEEKDAYS.index(row['DayOftheWeek'])
        current = first + timedelta(days=(weekday - first.weekday()) % 7)
        if current > last:
            raise ValueError('Course date and weekday disagree')
        session = (start, end, venue, category, row['Course Title'], clean(row['Age Min']), clean(row['Age Max']), row['Course_ID'])
        while current <= last:
            days.setdefault(current.isoformat(), set()).add(session)
            current += timedelta(days=7)
    if not days:
        raise ValueError('City file has no swim or skate sessions')
    return {'venues': used, 'days': {day: sorted(rows) for day, rows in sorted(days.items())}}


def refresh():
    metadata = json.loads(download(PACKAGE))['result']
    if metadata['license_id'] != 'open-government-licence-toronto':
        raise ValueError('Review the city data licence before publishing')
    files = {r['name']: r for r in metadata['resources']}
    inputs = []
    for name in ('Drop-in.csv', 'Locations.csv'):
        raw = download(files[name]['url']).decode('utf-8-sig')
        inputs.append(csv.DictReader(io.StringIO(raw)))
    data = parse_schedule(*inputs)
    data['source_modified'] = files['Drop-in.csv']['last_modified'][:10]
    data['checked_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temp = OUTPUT.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
    temp.replace(OUTPUT)


if __name__ == '__main__':
    refresh()
