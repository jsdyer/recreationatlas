"""Keep dated, validated price editions from Meadow Trove. No network in builds."""
import argparse
import csv
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
from datetime import date, datetime, timezone
from urllib.parse import urlsplit, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
from zoneinfo import ZoneInfo
from time import sleep

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'web/data/prices'
INDEX = 'https://meadowtrove.com/open-data'
ICE_HISTORY = 'https://ice.meadowtrove.com/ice-rate-changes-2027/'
TABLES = {
    'ice': ('ice', 'youth-ice-rates', '2026', 'place arena province youth_prime_per_hour_cad youth_nonprime_per_hour_cad adult_prime_per_hour_cad tax youth_prime_with_tax_cad who_gets_the_youth_rate source checked'),
    'ski': ('ski', 'canada-lift-ticket-prices', '2026-27', 'hill town province adult_day_lowest_posted_cad adult_day_highest_posted_cad sales_tax adult_day_highest_compared_cad price_page_says_2026_27 source checked'),
    'clay': ('clay', 'canada-pottery-memberships', '2026', 'studio town province type plan price_posted_cad period sales_tax per_month_compared_cad hours_a_month kiln_firing source checked'),
    'history': ('ice', 'canada-ice-price-history', 'multi-year', 'place province rate fee_year starts_on price_per_hour_cad tax status note source checked'),
    'rentals': ('ski', 'canada-ski-rental-prices', '2026-27', 'hill town province adult_set_day_posted_cad sales_tax adult_set_day_compared_cad child_set_day_posted_cad child_ages adult_part_day_posted_cad helmet helmet_extra_posted_cad older_price_page notes source checked'),
    'snowshoes': ('ski', 'canada-snowshoe-lenders', '2026', 'lender town province type lends_snowshoes lends_cross_country_skis free loan_length conditions page_read source checked'),
}
OPTIONAL = {
    'clay': {'hours_a_month', 'per_month_compared_cad'},
    'ice': {'youth_nonprime_per_hour_cad'},
    'history': {'starts_on', 'note'},
    'rentals': {'child_set_day_posted_cad', 'child_ages', 'adult_part_day_posted_cad',
                'helmet_extra_posted_cad', 'older_price_page', 'notes'},
    'snowshoes': {'loan_length'},
}
TZ = ZoneInfo('America/Halifax')
MAX_BYTES = 6000000

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.counts = {}
        self.section = self.cell = None
    def handle_starttag(self, tag, attrs):
        url = dict(attrs).get('href')
        if tag == 'a' and url:
            self.links.append(urljoin(INDEX, url))
            if url.startswith('#'):
                self.section = url[1:]
        elif tag == 'td' and self.section:
            self.cell = ''

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag == 'td' and self.cell is not None:
            value = self.cell.strip().replace(',', '')
            if value.isdigit():
                self.counts.setdefault(self.section, set()).add(int(value))
                self.section = None
            self.cell = None
        elif tag == 'tr':
            self.section = self.cell = None

def published_counts(html):
    index = Links()
    index.feed(html)
    index.close()
    counts = {}
    for key, (_, prefix, _, _) in TABLES.items():
        found = index.counts.get(prefix, set())
        if len(found) != 1 or min(found) < 1:
            raise ValueError(f'{key}: missing or ambiguous row count on the publisher index')
        counts[key] = min(found)
    return counts

def sources(html=None):
    links = Links()
    if html is not None:
        links.feed(html)
    out = {}
    for key, (host, prefix, seed, _) in TABLES.items():
        start = f'https://{host}.meadowtrove.com/data/{prefix}'
        if seed == 'multi-year':
            url = start + '.csv'
            if html is not None and url not in links.links:
                raise ValueError(f'{key}: missing multi-year CSV on the publisher index')
            out[key] = url
            continue
        start += '-'
        if html is None:
            out[key] = start + seed + '.csv'
            continue
        candidates = [url for url in links.links if re.fullmatch(re.escape(start) + r'20\d\d(?:-\d\d)?\.csv', url)]
        if not candidates:
            raise ValueError(f'{key}: no matching CSV link on the publisher index')
        out[key] = max(candidates)
    return out

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def get(url):
    for attempt in range(3):
        try:
            request = Request(url, headers={'User-Agent': 'CoolCode-RecreationAtlas/1.0 (+https://coolcode.ca/recreationatlas/prices/)'})
            with build_opener(NoRedirect).open(request, timeout=35) as res:
                data = res.read(MAX_BYTES + 1)
                if res.status != 200 or not data or len(data) > MAX_BYTES:
                    raise ValueError('Unexpected response for ' + url)
                return data
        except OSError:
            if attempt == 2:
                raise
            sleep(3 * (attempt + 1))

def fields_for(key, season):
    return TABLES[key][3].replace('2026_27', season.replace('-', '_')).split()

def parse(key, raw, season, today):
    fields = fields_for(key, season)
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    if sorted(reader.fieldnames or []) != sorted(fields):
        raise ValueError(f'{key}: unexpected CSV fields')
    seen, result = set(), []
    identity_fields = fields[:4] if key == 'history' else fields[:3]
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f'{key}: incomplete or shifted record')
        item = {k: row[k].strip() for k in fields}
        for k, v in item.items():
            if not v and k in OPTIONAL.get(key, ()):
                continue
            if not v or v[0] in '=+-@' or len(v)>2500 or '\x00' in v:
                raise ValueError(f'{key}: invalid {k} on line {reader.line_num}')
            if k.endswith('_cad') or k == 'hours_a_month':
                if not re.fullmatch(r'\d{1,6}(?:\.\d{1,2})?', v):
                    raise ValueError(f'{key}: invalid number on line {reader.line_num}')
                item[k] = float(v)
        url = urlsplit(item['source'])
        if (url.scheme not in ('https','http') or not url.hostname or url.username is not None
                or (key != 'snowshoes' and item.get('sales_tax',item.get('tax')) not in ('extra','included','not stated'))
                or item['province'] not in 'AB BC MB NB NL NS NT NU ON PE QC SK YT'.split()
                or not re.fullmatch(r'20\d{2}-\d{2}-\d{2}', item['checked'])
                or date.fromisoformat(item['checked']) > today):
            raise ValueError(f'{key}: invalid source, province, tax or check date')
        if key == 'ski':
            label = fields[7]
            if item[label] not in ('yes', 'no') or item[fields[3]] > item[fields[4]]:
                raise ValueError('invalid ski season or range')
            item['seasonLabelled'] = item.pop(label) == 'yes'
        if key == 'clay' and (item['period']=='period not stated') != (item['per_month_compared_cad']==''):
            raise ValueError('inconsistent billing period')
        if key == 'history':
            start = item['starts_on']
            if (item['status'] not in ('posted', 'proposed')
                    or item['rate'] not in ('adult_prime', 'youth_prime', 'adult_nonprime', 'youth_nonprime')
                    or not re.fullmatch(r'20[0-9]{2}', item['fee_year'])
                    or (start and date.fromisoformat(start).isoformat() != start)):
                raise ValueError('invalid ice fee year, date, rate or status')
        if key == 'rentals' and item['helmet'] not in ('included', 'extra', 'not stated'):
            raise ValueError('invalid helmet inclusion')
        if key == 'snowshoes' and (item['lends_snowshoes'] != 'yes'
                or item['lends_cross_country_skis'] not in ('yes', 'no')
                or item['free'] not in ('yes', 'by donation', 'not stated')
                or item['page_read'] not in ('live page', 'saved copy')):
            raise ValueError('invalid snowshoe lending conditions')
        identity = tuple(item[k].casefold() for k in identity_fields)
        if identity in seen:
            raise ValueError(f'{key}: duplicate listing')
        seen.add(identity)
        result.append(item)
    if not result:
        raise ValueError(f'{key}: empty CSV')
    return sorted(result, key=lambda r: tuple(r[f].casefold() for f in identity_fields))

def dump(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',',':'))+'\n').encode()

def verify_ice_expansion(rows, old, path):
    """The main directory can lag the totals attached to the ice history download."""
    def keys(records):
        return {(r['place'], r['province'], r['rate'], r['fee_year']) for r in records}
    if not old or not keys(json.loads((path / old['file']).read_text())) <= keys(rows):
        raise ValueError('history: expanded file is missing earlier rates')
    page = get(ICE_HISTORY).decode('utf-8')
    counts = re.findall(r'<a href="/data/canada-ice-price-history\.csv">[^<]+</a>:\s*'
                        r'([\d,]+) prices from ([\d,]+) towns\b', page)
    towns = {(r['place'], r['province']) for r in rows}
    if len(counts) != 1 or tuple(int(n.replace(',', '')) for n in counts[0]) != (len(rows), len(towns)):
        raise ValueError('history: row or town count disagrees with the ice history page')
    print(f'Verified {len(rows)} rates in {len(towns)} towns against {ICE_HISTORY}')


def refresh(files, urls, clock, path=OUTPUT, expected=None):
    day = clock.astimezone(TZ).date()
    now = clock.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    status = path / 'status.json'
    previous = json.loads(status.read_text()) if status.exists() else {}
    if previous.get('checkedAt','') > now:
        raise ValueError('Collection clock moved backwards')
    tables, pending = {}, {}
    for key, (_, prefix, seed, _) in TABLES.items():
        url = urls[key]
        season = seed if seed == 'multi-year' else url.split(prefix+'-')[-1].removesuffix('.csv')
        raw = files[key]
        rows = parse(key, raw, season, clock.astimezone(timezone.utc).date())
        old = previous.get('tables',{}).get(key, {})
        if expected is not None and len(rows) != expected[key]:
            if key == 'history' and len(rows) > expected[key]:
                verify_ice_expansion(rows, old, path)
            else:
                raise ValueError(f'{key}: row count disagrees with the publisher index')
        latest = max(row['checked'] for row in rows)
        if old and (len(rows)<old['rows'] * .85 or season<old['season'] or latest<old['latest']):
            raise ValueError(f'{key}: coverage loss or stale source, keeping prior edition')
        payload = dump(rows)
        digest = hashlib.sha256(season.encode()+payload).hexdigest()
        history = list(old.get('history',[]))
        if not history or history[-1]['digest'] != digest:
            stem = f'{key}/{day.isoformat()}-{digest[:12]}'
            meta = dict(source=url, rows=len(rows), season=season, latest=latest, first=min(row['checked'] for row in rows),
                        capturedAt=now, date=day.isoformat(), digest=digest, file=stem+'.json', csv=stem+'.csv',
                        sha256=hashlib.sha256(raw).hexdigest())
            if (path/meta['csv']).exists():
                stem += '-' + now[11:19].replace(':','')
                meta.update(file=stem+'.json', csv=stem+'.csv')
            pending[meta['file']],pending[meta['csv']] = payload,raw
            history.append(meta)
        tables[key] = dict(history[-1], history=history, checkedAt=now)
    result = dict(checkedAt=now, rows=sum(t['rows'] for t in tables.values()),
                  latest=max(t['latest'] for t in tables.values()), tables=tables,
                  history=sorted(set(m['date'] for t in tables.values() for m in t['history'])))
    # All responses must validate before publishing a new index.
    for name, data in pending.items():
        target = path/name
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open('xb') as f:
            f.write(data)
    status.with_suffix('.tmp').write_bytes(dump(result))
    status.with_suffix('.tmp').replace(status)
    return result

if __name__=='__main__':
    argp = argparse.ArgumentParser(description=__doc__)
    argp.add_argument('--seed', type=Path, help='Directory of the original downloaded CSV files for first import')
    seed = argp.parse_args().seed
    if seed and (OUTPUT/'status.json').exists():
        raise SystemExit('Only use --seed for a new archive')
    html = None if seed else get(INDEX).decode('utf8')
    urls = sources(html)
    counts = None if seed else published_counts(html)
    files = {k: (seed / u.split('/')[-1]).read_bytes() if seed else get(u) for k,u in urls.items()}
    result = refresh(files, urls, datetime.now(timezone.utc), expected=counts)
    print(result['checkedAt'], {k:v['rows'] for k,v in result['tables'].items()})
