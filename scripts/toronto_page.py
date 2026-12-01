from datetime import datetime
from html import escape
import json
from pathlib import Path
from zoneinfo import ZoneInfo

CREDIT = 'https://open.toronto.ca/dataset/registered-programs-and-drop-in-courses-offering/'
ROUTE = 'toronto-drop-in'
TITLE = 'Toronto drop-in swim and skate times'


def clock(minutes):
    return f'{minutes // 60:02}:{minutes % 60:02}'


def build_schedule(root, stage, tool):
    snapshot = root / 'schedules/toronto.json'
    if not snapshot.exists():
        return []
    data = json.loads(snapshot.read_text())
    days = list(data['days'])
    checked = datetime.fromisoformat(data['checked_at']).astimezone(ZoneInfo('America/Toronto')).date().isoformat()
    example_date = next((day for day in days if day >= checked), days[-1])
    sessions = data['days'][example_date]
    example = []
    for category in ('Swim', 'Skate'):
        row = next((r for r in sessions if r[3] == category), None)
        if row is not None:
            start, end, venue, _, title, *_ = row
            name, address, _ = data['venues'][venue]
            example.append(f'<li><strong>{escape(title)}</strong> at {escape(name)}, {escape(address)} · {clock(start)}–{clock(end)}</li>')

    prefix = f'https://coolcode.ca/{tool["id"]}/places/{ROUTE}/'
    directory = stage / 'places' / ROUTE
    directory.mkdir()
    records = directory / 'dates'
    records.mkdir()
    for day, rows in data['days'].items():
        (records / (day + '.json')).write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
    (directory / 'locations.json').write_text(json.dumps(data['venues'], ensure_ascii=False, separators=(',', ':')))
    status = {'checked_at': data['checked_at'], 'source_modified': data['source_modified'],
              'first': days[0], 'last': days[-1], 'dates': days, 'count': sum(map(len, data['days'].values())),
              'locations': len(data['venues'])}
    (directory / 'status.json').write_text(json.dumps(status, separators=(',', ':')) + '\n')
    source = (Path(__file__).parent / 'toronto_page.html').read_text()
    fields = {'TITLE': TITLE, 'URL': prefix, 'SOURCE': CREDIT, 'CHECKED': checked,
              'MODIFIED': data['source_modified'], 'FIRST': days[0], 'LAST': days[-1], 'COUNT': f'{status["count"]:,}',
              'LOCATIONS': f'{len(data["venues"]):,}', 'EXAMPLE_DATE': example_date,
              'EXAMPLE_COUNT': str(len(sessions)), 'EXAMPLES': ''.join(example)}
    for key, val in fields.items():
        source = source.replace('{{' + key + '}}', val)
    (directory / 'index.html').write_text(source)
    return [(ROUTE, TITLE, prefix)]
