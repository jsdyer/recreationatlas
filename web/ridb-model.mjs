import { normalise, searchTokens } from './model.mjs';

export const kindName = kind => kind === 'Rec Area' ? 'Recreation area' : kind;
export const activityName = label => label.toLowerCase().replace(/^\w/, s => s.toUpperCase());

export function directory({ rows, agencies, activities, states }) {
  const areas = new Map(rows.filter(r => r[2] === 'Rec Area').map(r => [r[0], r[1]]));
  return rows.map(([id, t, kind, lat, lon, city, state, tags, owners, reserve, parent, units, date]) => {
    const point = lat && lon ? [lat, lon] : null;
    const area = areas.get(parent);
    const labels = tags.map(code => activityName(activities[code])).sort();
    const managers = owners.map(code => agencies[code]).sort();
    const text = normalise([id, t, area, kindName(kind), city, state, states[state], ...labels, ...managers].join(' '));
    return { ridb: true, key: (kind === 'Rec Area' ? 'a' : 'f') + id, id, t, kind, point, city, state,
      tags, owners, reserve, area, units, date, labels, managers, text };
  });
}

export function miles([a, b], [x, y]) {
  const rad = Math.PI / 180;
  const half = d => Math.sin(d * rad / 2) ** 2;
  const h = half(x - a) + Math.cos(x * rad) * Math.cos(a * rad) * half(y - b);
  return 2 * 3958.8 * Math.asin(Math.sqrt(Math.min(1, h)));
}

export function find(rows, { q, state, type, activity, agency, reserve, origin, radius }) {
  const words = searchTokens(q);
  const result = [];
  for (const row of rows) {
    if ((state && state !== (row.state || 'unknown')) || (type && type !== row.kind)
        || (activity && !row.tags.includes(activity)) || (agency && !row.owners.includes(agency))
        || (reserve && !row.reserve) || !words.every(token => row.text.includes(token))) continue;
    if (origin) {
      if (!row.point || origin === row) continue;
      const distance = miles(origin.point, row.point);
      if (distance <= radius) result.push({ ...row, distance });
    } else result.push(row);
  }
  return origin ? result.sort((a, b) => a.distance - b.distance) : result;
}

export function sourceLink(row) {
  if (row.kind === 'Campground' && /^\d+$/.test(row.id)) {
    return ['Campground details ↗', 'https://www.recreation.gov/camping/campgrounds/' + row.id];
  }
  return ['Find on Recreation.gov ↗', 'https://www.recreation.gov/search?q=' + encodeURIComponent(row.t)];
}
