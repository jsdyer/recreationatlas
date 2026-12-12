import { createMap, resize } from './atlas-map.mjs';
import { activityName, directory, find, kindName, sourceLink } from './ridb-model.mjs';

const el = id => document.getElementById(id);
const us = id => el('us-' + id);
const map = createMap('us-');
const format = n => n.toLocaleString('en-CA');
const selectors = ['state', 'type', 'activity', 'agency'];
let rows, config, loading, matches, shown, origin;
const initial = new URL(location.href);
const canadianURL = initial.searchParams.get('view') === 'us' ? location.pathname : initial.href;
const directoryURL = new URL('?view=us', location.href);

function node(tag, text, cls) {
  const result = document.createElement(tag);
  result.textContent = text;
  if (cls) result.className = cls;
  return result;
}

function renderCard(row, insideMap = false) {
  const card = node('article', '', 'record');
  const area = row.area && row.area !== row.t ? row.area : '';
  const town = [row.city, row.state].filter(Boolean).join(', ');
  const summary = [kindName(row.kind), town, row.reserve ? 'Reservable' : ''].filter(Boolean).join(' · ');
  card.append(node('h3', row.t), node('p', summary));
  if (row.distance != null) {
    card.append(node('strong', row.distance.toFixed(1) + ' mi straight line'));
  }
  if (area) card.append(node('p', area));
  if (row.managers.length) card.append(node('p', row.managers.join(' · '), 'us-detail'));
  if (row.units) card.append(node('strong', format(row.units) + (row.units === 1 ? ' listed unit' : ' listed units')));
  if (row.labels.length) {
    const topics = node('details', '');
    topics.append(node('summary', row.labels.slice(0, 3).join(' · ') +
      (row.labels.length > 3 ? ' +' + (row.labels.length - 3) : '')), node('p', row.labels.join(' · ')));
    card.append(row.labels.length > 3 ? topics : node('p', row.labels.join(' · ')));
  }
  const [text, href] = sourceLink(row);
  const link = node('a', text);
  link.href = href;
  link.rel = 'noreferrer';
  card.append(node('p', 'RIDB ' + row.id + (row.date ? ' · Updated ' + row.date : ''), 'us-detail'), link);
  const actions = node('div', '', 'us-actions');
  if (row.point) {
    const nearby = node('button', 'Find nearby');
    nearby.type = 'button';
    nearby.title = 'Start a new search around this point';
    nearby.onclick = () => {
      apply({ near: row.key });
      us('nearby').scrollIntoView({ block: 'center' });
      us('radius').focus({ preventScroll: true });
    };
    actions.append(nearby);
    map.addMapLinks(actions, row, insideMap);
  }
  card.append(actions);
  return card;
}

function readFilters() {
  const filters = { q: us('query').value.trim(), reserve: us('reserve').checked };
  for (const id of selectors) filters[id] = us(id).value;
  if (origin) Object.assign(filters, { near: origin.key, radius: us('radius').value });
  return filters;
}

function showMore() {
  for (const row of matches.slice(shown, shown + config.pageSize)) us('results').append(renderCard(row));
  shown = Math.min(shown + config.pageSize, matches.length);
  us('more').hidden = shown === matches.length;
  us('status').textContent = matches.length
    ? 'Showing ' + format(shown) + ' of ' + format(matches.length) + (matches.length === 1 ? ' match' : ' matches') +
      ' · ' + format(matches.filter(r => r.reserve).length) + ' marked reservable'
    : 'No matches. Clear a filter, try a different name or widen the distance.';
}

function search() {
  const filters = readFilters();
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value) params.set(key, value);
  directoryURL.hash = params.toString();
  us('share').href = directoryURL;
  matches = find(rows, { ...filters, origin });
  shown = 0;
  us('results').replaceChildren();
  showMore();
  map.updateMap(matches, us('edition').textContent + ' Locations can refer to an office. Check the entrance.', renderCard);
}

function apply(filters) {
  us('query').value = (filters.q || '').slice(0, 140);
  for (const id of [...selectors, 'radius']) {
    us(id).value = filters[id] || '';
    if (us(id).selectedIndex < 0) us(id).selectedIndex = 0;
  }
  us('reserve').checked = filters.reserve === 'true';
  origin = filters.near ? rows.find(row => row.key === filters.near && row.point) : null;
  us('nearby').hidden = !origin;
  us('origin').textContent = origin ? 'From ' + origin.t : '';
  search();
}

function options(id, title, values, label) {
  const items = [...new Set(values)].map(v => [label(v), v]);
  items.sort(([a], [b]) => a.localeCompare(b));
  us(id).replaceChildren(new Option(title, ''), ...items.map(([text, value]) => new Option(text, value)));
}

async function load() {
  loading = true;
  us('status').textContent = 'Loading Recreation.gov listings…';
  us('retry').hidden = true;
  try {
    const [data, settings] = await Promise.all(['./us-data/places.json', './ridb-config.json'].map(async path => {
      const response = await fetch(new URL(path, import.meta.url));
      if (!response.ok) throw new Error('Directory unavailable');
      return response.json();
    }));
    config = settings;
    rows = directory(data);
    const s = data.status;
    us('edition').textContent = format(s.facilities) + ' facilities · ' + format(s.areas) +
      ' areas · RIDB export ' + s.exportDate + '. Check dates and availability on Recreation.gov.';
    const about = node('a', 'Coverage and sources');
    about.href = '#us-sources';
    about.onclick = () => { us('sources').open = true; };
    us('edition').append(' ', about);
    options('state', 'All states', rows.map(r => r.state || 'unknown'), code => data.states[code] || 'State unlisted');
    options('type', 'All types', rows.map(r => r.kind), kindName);
    options('activity', 'All activities', rows.flatMap(r => r.tags), code => activityName(data.activities[code]));
    options('agency', 'All agencies', rows.flatMap(r => r.owners), code => data.agencies[code]);
    us('radius').replaceChildren(...settings.radiusMiles.map(n => new Option(n + ' miles', n)));
    us('examples').replaceChildren('Try');
    for (const [title, values] of settings.examples) {
      const button = node('button', title);
      button.type = 'button';
      button.onclick = () => apply(values);
      us('examples').append(button);
    }
    apply(initial.searchParams.get('view') === 'us' ? Object.fromEntries(new URLSearchParams(initial.hash.slice(1))) : {});
    us('fields').hidden = false;
  } catch {
    rows = undefined;
    us('status').textContent = 'The directory could not load. Retry or visit Recreation.gov directly.';
    us('retry').hidden = false;
  } finally {
    loading = false;
  }
}

function switchView() {
  const active = new URLSearchParams(location.search).get('view') === 'us';
  el('canada').hidden = active;
  el('us').hidden = !active;
  el(active ? 'ca-link' : 'us-link').removeAttribute('aria-current');
  el(active ? 'us-link' : 'ca-link').setAttribute('aria-current', 'page');
  if (active && !loading && !rows) load();
  else if (active && rows && location.hash.includes('=') && location.hash !== directoryURL.hash) {
    apply(Object.fromEntries(new URLSearchParams(location.hash.slice(1))));
  }
  requestAnimationFrame(active ? map.resize : resize);
}

for (const id of ['ca-link', 'us-link']) el(id).onclick = event => {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
  event.preventDefault();
  if (el(id).hasAttribute('aria-current')) return;
  history.pushState(null, '', id === 'us-link' ? directoryURL : canadianURL);
  switchView();
};
us('retry').onclick = load;
let timer;
us('query').oninput = () => { clearTimeout(timer); timer = setTimeout(search, 150); };
for (const id of [...selectors, 'reserve', 'radius']) us(id).onchange = search;
us('reset').onclick = () => apply({});
us('remove').onclick = () => apply({ ...readFilters(), near: '', reserve: String(us('reserve').checked) });
us('more').onclick = showMore;
window.addEventListener('popstate', switchView);
window.addEventListener('hashchange', switchView);
switchView();
