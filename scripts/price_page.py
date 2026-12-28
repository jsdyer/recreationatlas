"""Build offline source metadata and a real example for no-script readers."""
from html import escape
from pathlib import Path
import json
from search_metadata import add_search_metadata
from prices import dump, parse
import hashlib
from datetime import datetime

NAMES = {'ice':'Hourly ice rentals', 'ski':'Adult ski lift tickets', 'clay':'Pottery memberships'}

def publish_prices(stage: Path, tool):
    directory = stage / 'data/prices'
    if not directory.exists():
        return
    status = json.loads((directory/'status.json').read_text())
    path = stage/'prices/index.html'
    page = path.read_text()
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
        dataset = {'@type':'Dataset','@id':base+'prices/#'+key,'name':name+' in Canada',
                   'creator':{'@type':'Organization','name':'Meadow Trove','url':'https://meadowtrove.com/open-data'},
                   'description':f"{table['rows']} listings with prices in CAD and operator source links. Selected listings only. Source pages checked {table['first']} to {table['latest']}.",
                   'license':'https://creativecommons.org/licenses/by/4.0/',
                   'isBasedOn':table['source'],
                   'distribution':{'@type':'DataDownload','contentUrl':base+'data/prices/'+table['csv'],'encodingFormat':'text/csv'}}
        datasets.append(dataset)
        r = next((r for r in rows if r.get('place')=='Vancouver' and r['province']=='BC'),rows[0])
        if key=='ice':
            place = r['place'] + ' · ' + r['arena']
            rate = f"${r['youth_prime_per_hour_cad']:.2f} per prime youth hour · {r['who_gets_the_youth_rate']}"
        elif key=='ski':
            place = r['hill']+' · '+r['town']
            rate = f"from ${r['adult_day_lowest_posted_cad']:.2f} per adult day"
        else:
            place = r['studio']+' · '+r['town']
            rate = f"${r['price_posted_cad']:.2f} {r['period']}"
        tax = r.get('tax', r.get('sales_tax'))
        samples.append(f'<li><a href="{escape(r["source"])}">{escape(place)}</a> · {escape(rate)} · tax {tax} · checked {r["checked"]} · <a href="../data/prices/{table["csv"]}">{name} CSV</a></li>')
    fallback = '<noscript><h2>Sample prices in CAD</h2><ul>'+''.join(samples)+'</ul>Enable JavaScript to filter and compare editions.</noscript>'
    page = page.replace('<form id="filters"',fallback+'<form id="filters"')
    meta = dict(tool,url=tool['url']+'prices/',title='Recreation prices',
                description='Compare Canadian hourly ice rentals, adult day lift tickets and pottery memberships across saved price editions.')
    path.write_text(add_search_metadata(page,meta,category='LifestyleApplication',datasets=datasets))
