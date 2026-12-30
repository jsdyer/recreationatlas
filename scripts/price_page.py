"""Build offline source metadata and a real example for no-script readers."""
from html import escape
from pathlib import Path
import csv
import io
import json
from search_metadata import add_search_metadata
from prices import dump, parse
import hashlib
from datetime import datetime

NAMES = {'ice':'Hourly ice rentals', 'history':'Ice rates by fee year',
         'ski':'Adult ski lift tickets', 'rentals':'Ski set rentals',
         'snowshoes':'Snowshoe lenders', 'clay':'Pottery memberships'}


def publish_ski_history(directory: Path, status):
    """Apply Meadow Trove's 29 Dec 2026 correction to the staging copy only."""
    table = status['tables']['ski']
    for meta in table['history']:
        if meta['season'] != '2026-27' or meta['date'] > '2026-12-29':
            continue
        csv_path, json_path = directory / meta['csv'], directory / meta['file']
        raw = csv_path.read_bytes()
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
        # Two early 29 Dec editions still had the old, hidden rate table.
        # Match the bad observation, never the ticket price or capture day alone.
        kept = [r for r in reader if not (
            r['hill'] == 'RED Mountain Resort' and r['town'] == 'Rossland' and
            r['province'] == 'BC' and r['checked'] == '2026-12-25' and
            r['adult_day_lowest_posted_cad'] == '159' and r['adult_day_highest_posted_cad'] == '209'
        )]
        if len(kept) == meta['rows']:
            continue
        if (len(kept) != meta['rows'] - 1 or hashlib.sha256(raw).hexdigest() != meta['sha256']
                or table['file'] == meta['file']):
            raise ValueError('Unexpected source for RED Mountain correction')
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(kept)
        edited = stream.getvalue().encode('utf-8-sig')
        rows = parse('ski', edited, meta['season'], datetime.fromisoformat(meta['capturedAt']).date())
        payload = dump(rows)
        digest = hashlib.sha256(meta['season'].encode() + payload).hexdigest()
        # Give returning readers fresh content URLs. Keep bookmarked downloads safe too.
        stem = f"ski/{meta['date']}-{digest[:12]}"
        meta.update(file=stem+'.json', csv=stem+'.csv', rows=len(rows), digest=digest,
                    first=min(r['checked'] for r in rows), latest=max(r['checked'] for r in rows),
                    sha256=hashlib.sha256(edited).hexdigest(), originalSha256=meta['sha256'],
                    correction='This edition omits RED Mountain. Meadow Trove corrected an outdated price table on 29 Dec 2026.')
        for path in (csv_path, directory / meta['csv']):
            path.write_bytes(edited)
        for path in (json_path, directory / meta['file']):
            path.write_bytes(payload)
    (directory / 'status.json').write_bytes(dump(status))


def version_prices(folder: Path, page: str):
    """Keep the tab list, controller, comparison code and archive index in sync."""
    def version(text, url, path):
        if text.count(url) != 1:
            raise ValueError(f'Expected one price resource reference: {url}')
        revision = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
        return text.replace(url, f'{url}?v={revision}')

    script = folder / 'prices.mjs'
    controller = version(script.read_text(), './model.mjs', folder / 'model.mjs')
    controller = version(controller, 'status.json', folder.parent / 'data/prices/status.json')
    script.write_text(controller)
    page = version(page, './prices.mjs', script)
    return version(page, './prices.css', folder / 'prices.css')


def publish_prices(stage: Path, tool):
    directory = stage / 'data/prices'
    if not directory.exists():
        return
    status = json.loads((directory/'status.json').read_text())
    publish_ski_history(directory, status)
    path = stage/'prices/index.html'
    page = version_prices(path.parent, path.read_text())
    base = 'https://coolcode.ca' + tool['url']
    datasets = []
    samples = []
    for key,name in NAMES.items():
        table = status['tables'][key]
        raw = (directory/table['csv']).read_bytes()
        normalized = (directory/table['file']).read_bytes()
        rows = parse(key,raw,table['season'],datetime.fromisoformat(status['checkedAt']).date())
        if (hashlib.sha256(raw).hexdigest()!=table['sha256'] or dump(rows)!=normalized or
                len(rows)!=table['rows'] or table['history'][-1]['file']!=table['file']):
            raise ValueError('Inconsistent published price edition: '+key)
        contents = 'loan conditions' if key == 'snowshoes' else 'prices in CAD'
        dataset = {'@type':'Dataset','@id':base+'prices/#'+key,'name':name+' in Canada',
                   'creator':{'@type':'Organization','name':'Meadow Trove','url':'https://meadowtrove.com/open-data'},
                   'description':f"{table['rows']} listings with {contents} and operator source links. Selected listings only. Source pages checked {table['first']} to {table['latest']}.",
                   'license':'https://creativecommons.org/licenses/by/4.0/',
                   'isBasedOn':table['source'],
                   'distribution':{'@type':'DataDownload','contentUrl':base+'data/prices/'+table['csv'],'encodingFormat':'text/csv'}}
        datasets.append(dataset)
        r = next((r for r in rows if r.get('place')=='Vancouver' and r['province']=='BC'),rows[0])
        if key=='ice':
            place = r['place'] + ' · ' + r['arena']
            rate = f"${r['youth_prime_per_hour_cad']:.2f} per prime youth hour · {r['who_gets_the_youth_rate']}"
        elif key=='history':
            place = r['place'] + ', ' + r['province']
            start = ' from ' + r['starts_on'] if r['starts_on'] else ' · start date not listed'
            rate = f"{r['fee_year']} · {r['rate'].replace('_',' ')} · " + \
                   f"${r['price_per_hour_cad']:.2f} per hour · {r['status']}{start}"
        elif key=='rentals':
            place = r['hill']+' · '+r['town']
            rate = f"${r['adult_set_day_posted_cad']:.2f} per adult day set"
        elif key=='snowshoes':
            place = r['lender']+' · '+r['town']
            rate = {'yes':'Free', 'not stated':'Fee not stated', 'by donation':'By donation'}[r['free']] + ' · ' + r['conditions']
        elif key=='ski':
            place = r['hill']+' · '+r['town']
            rate = f"from ${r['adult_day_lowest_posted_cad']:.2f} per adult day"
        else:
            place = r['studio']+' · '+r['town']
            rate = f"${r['price_posted_cad']:.2f} {r['period']}"
        tax = r.get('tax', r.get('sales_tax'))
        if tax:
            rate += ' · tax ' + tax
        samples.append(f'<li><a href="{escape(r["source"])}">{escape(place)}</a> · {escape(rate)} · checked {r["checked"]} · <a href="../data/prices/{table["csv"]}">{name} CSV</a></li>')
    fallback = '<noscript><h2>Sample prices and loan conditions</h2><ul>'+''.join(samples)+'</ul>Enable JavaScript to filter and compare editions.</noscript>'
    page = page.replace('<form id="filters"',fallback+'<form id="filters"')
    meta = dict(tool,url=tool['url']+'prices/',title='Recreation prices',
                description='Compare Canadian ice fees by year, lift tickets, ski rentals and pottery plans. Find snowshoe lenders and check loan conditions.')
    path.write_text(add_search_metadata(page,meta,category='LifestyleApplication',datasets=datasets))
