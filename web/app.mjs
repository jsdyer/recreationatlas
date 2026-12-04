import { addMapLinks, resetMap, updateMap } from './atlas-map.mjs';
import { matches, recordText } from './model.mjs';
const byId = id => document.getElementById(id);
const elements = { group: byId('group'), options: byId('group-options'), query: byId('query'), status: byId('status'), results: byId('results'), more: byId('more') };
const params = new URLSearchParams(location.search);
let config, index, selectedGroup, records = [], matched = [], visible = 30, requestNumber = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function renderCard(record, insideMap = false) {
  const card = element('article', '', 'record');
  card.append(element('h3', record.t), element('p', record.s));
  const list = document.createElement('dl');
  for (const [label, value] of record.d || []) list.append(element('dt', label), element('dd', value));
  if (record.point) {
    const shape = record.geometry.toLowerCase();
    const location = shape === 'point' ? 'Published point' : 'One point on the recorded ' +
      (shape.includes('polygon') ? 'area' : shape.includes('line') ? 'line' : 'site');
    list.append(element('dt', 'Map location'), element('dd', location + '. Check the entrance before visiting.'));
  }
  card.append(list);
  try {
    const destination = new URL(record.l);
    if (destination.protocol === 'https:') {
      const link = element('a', 'Original source');
      link.href = destination.href;
      link.rel = 'noopener';
      card.append(link);
    }
  } catch { /* An invalid source URL is omitted. */ }
  addMapLinks(card, record, insideMap);
  return card;
}
function render(more = false) {
  if (!selectedGroup) return;
  matched = records.filter(record => matches(record, elements.query.value));
  const share = new URL(location.pathname, location.origin);
  share.searchParams.set('area', selectedGroup.code);
  share.searchParams.set('q', elements.query.value.trim());
  byId('share').href = share;
  byId('share').hidden = false;
  elements.results.replaceChildren();
  for (const record of matched.slice(0, visible)) {
    elements.results.append(renderCard(record));
  }
  if (!more) updateMap(matched, `${selectedGroup.name} · Catalogue retrieved ${index.retrieved}. Lines and areas use one representative point. Check access before visiting.`, renderCard);
  const noun = matched.length === 1 ? 'record' : 'records';
  elements.status.textContent = `${matched.length.toLocaleString('en-CA')} matching ${noun} in ${selectedGroup.name}. Showing ${Math.min(visible, matched.length).toLocaleString('en-CA')}.`;
  elements.more.hidden = matched.length <= visible;
}
function currentGroup() {
  const typed = elements.group.value.trim().toLocaleLowerCase('en-CA');
  return index.groups.find(group => group.name.toLocaleLowerCase('en-CA') === typed || group.code.toLocaleLowerCase('en-CA') === typed);
}
async function loadGroup(group) {
  selectedGroup = null;
  byId('share').hidden = true;
  if (!group) {
    requestNumber++;
    resetMap();
    elements.status.textContent = 'Choose a place from the suggestions to load its records.';
    elements.results.replaceChildren();
    elements.more.hidden = true;
    return;
  }
  resetMap();
  const request = ++requestNumber;
  elements.status.textContent = `Loading ${group.name}…`;
  elements.results.replaceChildren();
  elements.more.hidden = true;
  try {
    const response = await fetch(new URL(`./data/${group.file}`, import.meta.url));
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (request !== requestNumber) return;
    if (!Array.isArray(data)) throw new Error('Unexpected data format');
    selectedGroup = group;
    elements.group.value = group.name;
    records = data.map(record => ({ ...record, _search: recordText(record) }));
    visible = 30;
    render();
  } catch (error) {
    if (request === requestNumber) elements.status.textContent = `Could not load ${group.name}. Check your connection and select the place again.`;
  }
}
elements.group.addEventListener('input', () => {
  const group = currentGroup();
  if (!group || group.code !== selectedGroup?.code) loadGroup(group);
});
let timer;
elements.query.addEventListener('input', () => {
  clearTimeout(timer);
  timer = setTimeout(() => { visible = 30; render(); }, 180);
});
elements.more.addEventListener('click', () => { visible += 30; render(true); });
try {
  const [configResponse, indexResponse] = await Promise.all([fetch(new URL('./config.json', import.meta.url)), fetch(new URL('./data/index.json', import.meta.url))]);
  if (!configResponse.ok || !indexResponse.ok) throw new Error('The catalogue could not be loaded');
  [config, index] = await Promise.all([configResponse.json(), indexResponse.json()]);
  byId('source-note').textContent = config.source_note;
  byId('credit').textContent = config.credit;
  byId('edition').textContent = `${index.count.toLocaleString('en-CA')} records. ${index.edition}. Retrieved ${index.retrieved}.`;
  byId('source').href = index.source;
  document.querySelector('label[for="group"]').textContent = config.label;
  document.querySelector('label[for="query"]').textContent = config.search;
  for (const group of index.groups) { const option = document.createElement('option'); option.value = group.name; elements.options.append(option); }
  for (const [title, url] of config.related) { const link = element('a', title); link.href = url; byId('related').append(link); }
  elements.query.value = params.get('q') ?? (params.has('area') ? '' : config.default_query);
  const initial = index.groups.find(group => group.code === (params.get('area') || config.default_group)) || index.groups[0];
  await loadGroup(initial);
} catch (error) {
  elements.status.textContent = 'The data catalogue could not be loaded. Reload the page to try again.';
}
