import { mapUrl } from './model.mjs';
import { located, clusters } from './map-model.mjs';

export function createMap(prefix = '') {
  const el = id => document.getElementById(prefix + id);
  const toggle = el('map-toggle'), panel = el('map-panel'), canvas = el('street-map');
  const details = el('map-selection'), notice = el('map-notice');
  let open = false, map, pins, rows = [], groups = [], zoom, card, selected, page = 0;
  const format = n => n.toLocaleString('en-CA');

  function choose(records, index = 0) {
    selected = records;
    page = index;
    details.replaceChildren();
    if (!records) return;
    if (records.length > 1) {
      const label = document.createElement('label'), select = document.createElement('select');
      label.textContent = format(records.length) + ' records at this marker';
      for (const [i, r] of records.entries()) select.add(new Option((i + 1) + '. ' + r.t, i));
      select.value = String(page);
      select.onchange = () => {
        page = Number(select.value);
        details.lastElementChild.replaceWith(card(records[page], true));
      };
      label.append(select);
      details.append(label);
    }
    details.append(card(records[page], true));
    details.focus({ preventScroll: true });
    details.scrollIntoView({ block: 'nearest' });
  }

  function draw() {
    if (!open || !map || !rows.length) return;
    const L = window.L;
    if (zoom !== map.getZoom()) {
      zoom = map.getZoom();
      groups = clusters(rows, point => map.project(point, zoom));
    }
    const bounds = map.getBounds().pad(.12);
    pins.clearLayers();
    for (const group of groups) {
      const records = group.rows, point = records[0].point;
      if (!bounds.contains(point)) continue;
      const many = records.length > 1;
      const extent = many ? L.latLngBounds(records.map(r => r.point)) : null;
      const expand = many && zoom < map.getMaxZoom() && !extent.getNorthEast().equals(extent.getSouthWest());
      const label = many ? (expand ? 'Zoom to ' : 'Browse ') + format(records.length) + ' records' : records[0].t;
      const icon = L.divIcon({ className: many ? 'atlas-pin grouped' : 'atlas-pin', iconSize: [42, 42],
        html: many ? format(records.length) : '●' });
      const pin = L.marker(point, { icon, title: label, riseOnHover: true });
      pin.on('add', () => {
        const marker = pin.getElement();
        marker.setAttribute('aria-label', label);
        marker.addEventListener('keydown', e => {
          if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); pin.fire('click'); }
        });
        if (selected && records.includes(selected[page])) marker.classList.add('chosen');
      }).addTo(pins);
      pin.on('click', () => {
        if (expand) {
          choose(null);
          const target = Math.max(zoom + 1, map.getBoundsZoom(extent, false, [90, 90]));
          map.setView(extent.getCenter(), Math.min(target, map.getMaxZoom()), { animate: false });
          canvas.focus({ preventScroll: true });
        } else {
          choose(records);
          draw();
        }
      });
    }
  }

  function fit() {
    if (!map || !rows.length) return;
    choose(null);
    map.fitBounds(rows.map(r => r.point), { padding: [32, 32], maxZoom: 16, animate: false });
    draw();
  }

  async function show(target) {
    open = true;
    panel.hidden = false;
    toggle.textContent = 'Hide map';
    toggle.setAttribute('aria-expanded', 'true');
    try {
      await import('./vendor/leaflet.js');
      if (!open || !rows.length) return;
      if (!map) {
        const L = window.L;
        map = L.map(canvas, { scrollWheelZoom: false, minZoom: 2, maxZoom: 19, zoomAnimation: false });
        map.attributionControl.setPrefix(false);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
          maxZoom: 19, referrerPolicy: 'origin',
          attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · Leaflet'
        }).on('tileerror', () => {
          notice.textContent = 'Some streets could not load. You can still select markers or use the list.';
        }).addTo(map);
        pins = L.layerGroup().addTo(map);
        map.on('moveend resize', draw);
      }
      map.invalidateSize({ pan: false });
      if (target && rows.includes(target)) {
        map.setView(target.point, 17, { animate: false });
        const neighbours = groups.find(g => g.rows.includes(target))?.rows || [target];
        choose(neighbours, neighbours.indexOf(target));
        draw();
        panel.scrollIntoView({ block: 'start' });
      } else fit();
    } catch {
      notice.textContent = 'The map could not load. The list and individual OpenStreetMap links remain available.';
    }
  }

  function hide() {
    open = false;
    panel.hidden = true;
    toggle.textContent = 'Load street map';
    toggle.setAttribute('aria-expanded', 'false');
    choose(null);
  }

  toggle.onclick = () => open ? hide() : show();
  el('map-fit').onclick = fit;

  function resetMap() {
    rows = [];
    zoom = undefined;
    groups = [];
    pins?.clearLayers();
    el('map-tools').hidden = true;
  }

  function updateMap(matches, caption, renderCard) {
    card = renderCard;
    rows = matches.filter(located);
    zoom = undefined;
    groups = [];
    choose(null);
    pins?.clearLayers();
    const missing = matches.length - rows.length;
    el('map-tools').hidden = !matches.length;
    toggle.disabled = !rows.length && !open;
    el('map-count').textContent = format(rows.length) + ' mapped' + (missing ? ' · ' + format(missing) + ' without usable coordinates, shown in the list' : '');
    el('map-caption').textContent = caption;
    panel.hidden = !rows.length || !open;
    if (rows.length && open) show();
  }

  function addMapLinks(parent, record, insideMap) {
    if (!located(record)) return;
    if (!insideMap) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'show-pin';
      button.textContent = 'Show on map';
      button.title = 'Loads street tiles from OpenStreetMap';
      button.onclick = () => show(record);
      parent.append(button);
    }
    const [lat, lon] = record.point;
    const link = document.createElement('a');
    link.href = mapUrl([lat, lon]);
    link.rel = 'noreferrer';
    link.textContent = 'OpenStreetMap ↗';
    parent.append(link);
  }

  return { addMapLinks, resetMap, updateMap, resize: () => map?.invalidateSize({ pan: false }) };
}

export const { addMapLinks, resetMap, updateMap, resize } = createMap();
