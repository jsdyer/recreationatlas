# Build source-backed static example pages and a sitemap.
from html import escape
import json
from pathlib import Path
import unicodedata
from urllib.parse import urlencode, urlsplit
import xml.etree.ElementTree as ET
from toronto_page import build_schedule


def normalise(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value).lower()) if not unicodedata.combining(c))


def build_results(root, stage, tool):
    config_path = root / 'web/config.json'
    index_path = root / 'web/data/index.json'
    if not config_path.exists() or not index_path.exists():
        return ''
    config = json.loads(config_path.read_text(encoding='utf-8'))
    index = json.loads(index_path.read_text(encoding='utf-8'))
    groups = {g['code']: g for g in index['groups']}
    directory = stage / 'places'
    directory.mkdir(exist_ok=True)
    routes = []
    for slug, title, group_code, query in config['examples']:
        group = groups.get(group_code)
        if not group:
            continue
        records = json.loads((root / 'web/data' / group['file']).read_text(encoding='utf-8'))
        tokens = normalise(query).split()
        hits = [r for r in records if all(token in normalise(' '.join([r.get('t', ''), r.get('s', ''), r.get('a', ''), r.get('k', ''), str(r.get('d', ''))])) for token in tokens)]
        if not hits:
            continue
        destination = directory / slug
        destination.mkdir()
        url = f"https://coolcode.ca/{tool['id']}/places/{slug}/"
        query_string = urlencode({'area': group_code, 'q': query})
        cards = []
        for record in hits[:10]:
            details = ''.join(f'<dt>{escape(str(k))}</dt><dd>{escape(str(v))}</dd>' for k, v in record.get('d', []))
            link = record.get('l', index['source'])
            if urlsplit(link).scheme != 'https':
                link = index['source']
            link = escape(link, quote=True)
            cards.append(f'<article class="record"><h2>{escape(record["t"])}</h2><p>{escape(record.get("s", ""))}</p><dl>{details}</dl><a href="{link}">Original source</a></article>')
        body = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · CoolCode</title><meta name="description" content="{escape(title, quote=True)}. Explore {len(hits)} records from {escape(group['name'], quote=True)}."><link rel="canonical" href="{url}"><link rel="stylesheet" href="../../style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="{tool['id']}"><header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="../../">{escape(tool['title'])}</a></header><main><h1>{escape(title)}</h1><p>{len(hits):,} matching records in {escape(group['name'])}. Showing up to ten examples.</p><p>{escape(index['edition'])}. Retrieved {escape(index['retrieved'])}.</p><p>{escape(config['source_note'])}</p><p><a href="../../?{escape(query_string, quote=True)}">Explore all matching records</a> · <a href="../">Browse other examples</a></p><div class="results">{''.join(cards)}</div><p>{escape(config['credit'])}</p><p><a href="{escape(index['source'], quote=True)}">About the source dataset</a></p><p>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></main></body></html>'''
        if slug == 'toronto-pools' and (root / 'schedules/toronto.json').exists():
            body = body.replace('<div class="results">', '<p><a href="../toronto-drop-in/">Find Toronto drop-in swim and skate times</a></p><div class="results">', 1)
        (destination / 'index.html').write_text(body, encoding='utf-8')
        routes.append((slug, title, url))
    routes.extend(build_schedule(root, stage, tool))
    links = ''.join(f'<li><a href="./{escape(slug)}/">{escape(title)}</a></li>' for slug, title, _ in routes)
    directory_html = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Examples · {escape(tool['title'])}</title><link rel="canonical" href="https://coolcode.ca/{tool['id']}/places/"><link rel="stylesheet" href="../style.css"><script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script></head><body><header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="../">{escape(tool['title'])}</a></header><main><h1>Explore examples</h1><p>{escape(config['source_note'])}</p><ul>{links}</ul></main></body></html>'''
    (directory / 'index.html').write_text(directory_html, encoding='utf-8')
    xml = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in [f"https://coolcode.ca/{tool['id']}/", f"https://coolcode.ca/{tool['id']}/places/"] + [item[2] for item in routes]:
        ET.SubElement(ET.SubElement(xml, 'url'), 'loc').text = url
    ET.ElementTree(xml).write(stage / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    if not routes:
        return ''
    first = ''.join(f'<li><a href="./places/{escape(slug)}/">{escape(title)}</a></li>' for slug, title, _ in routes)
    return f'<section class="sample-pages"><h2>Explore examples</h2><ul>{first}</ul><a href="./places/">All example pages</a></section>'
