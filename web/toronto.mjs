import {matches, torontoNow, timeLabel} from './toronto-model.mjs';

const $ = id => document.getElementById(id);
const date = $('date'), kind = $('kind'), timing = $('timing'), search = $('search');
const status = $('status'), cards = $('sessions'), more = $('more');
const pageSize = 30;
let rows = [], venues = {}, info, request = 0, selected = '', shown = pageSize;
let today = torontoNow().date;
const clock = () => torontoNow();
function element(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}
function render() {
  if (selected !== date.value || !info) return;
  const now = clock();
  const filters = {category: kind.value, date: selected, timing: timing.value, query: search.value};
  const list = rows.filter(row => matches(row, venues[row[2]], filters, now));
  cards.replaceChildren();
  for (const [start, end, id, , title, min, max, course] of list.slice(0, shown)) {
    const [name, address, district] = venues[id];
    const card = element('article', '');
    card.className = 'record';
    card.append(element('h3', title), element('p', timeLabel(start) + '–' + timeLabel(end) + ' · ' + name),
      element('p', [address, district].filter(Boolean).join(' · ')));
    const ages = (min && max) ? 'Ages ' + min + '–' + max : (min ? 'Age ' + min + '+' : (max ? 'Through age ' + max : ''));
    card.append(element('p', [ages, 'City course ' + course].filter(Boolean).join(' · ')));
    const official = element('a', 'City facility schedule');
    official.href = 'https://www.toronto.ca/explore-enjoy/parks-recreation/places-spaces/parks-and-recreation-facilities/location/?id=' + encodeURIComponent(id);
    card.append(official);
    cards.append(card);
  }
  more.hidden = list.length <= shown;
  const historical = info.last < now.date ? ' This snapshot’s schedule has ended.' : '';
  status.textContent = list.length + ' matching sessions on ' + selected + ' (Toronto time).' + historical +
    (list.length > shown ? ' Showing the first ' + shown + '.' : '') +
    (!list.length && timing.value !== 'all' ? ' Choose all times to see other sessions on this day.' : '');
}
async function json(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error('Schedule file unavailable');
  return res.json();
}
async function loadDate() {
  const token = ++request, day = date.value;
  selected = ''; shown = pageSize; cards.replaceChildren(); more.hidden = true;
  if (!info.dates.includes(day)) {
    status.textContent = 'No published sessions in this snapshot for the selected date.';
    return;
  }
  status.textContent = 'Loading sessions for ' + day + '…';
  try {
    const dayRows = await json('./dates/' + day + '.json');
    if (token !== request) return;
    rows = dayRows; selected = day; render();
  } catch {
    if (token === request) status.textContent = 'This date could not be loaded. Select another date or check the city schedule.';
  }
}
async function start() {
  [info, venues] = await Promise.all([json('./status.json'), json('./locations.json')]);
  date.value = info.dates.includes(today) ? today : (info.dates.find(day => day >= today) || info.last);
  timing.value = date.value === today ? 'remaining' : 'all';
  date.addEventListener('change', () => { if (date.value !== clock().date) timing.value = 'all'; loadDate(); });
  timing.addEventListener('change', () => {
    if (timing.value !== 'all' && date.value !== clock().date) {
      if (!info.dates.includes(clock().date)) {
        timing.value = 'all';
        status.textContent = 'Today falls outside this saved schedule. Choose a date in the published range.';
        return;
      }
      date.value = clock().date; loadDate(); return;
    }
    shown = pageSize; render();
  });
  for (const input of [kind, search]) input.addEventListener('input', () => { shown = pageSize; render(); });
  more.addEventListener('click', () => { shown += pageSize; render(); });
  setInterval(() => {
    const next = clock().date;
    if (next !== today && timing.value !== 'all') {
      date.value = next; loadDate();
    } else if (selected) render();
    today = next;
  }, 60000);
  await loadDate();
}
start().catch(() => { status.textContent = 'The saved schedule could not be loaded. The published examples and city links below are available.'; });
