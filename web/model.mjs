export function normalise(value) {
  return String(value ?? '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('en-CA');
}
export function searchTokens(value) {
  return normalise(value).trim().split(/\s+/).filter(Boolean);
}
export function recordText(record) {
  return normalise([record.t, record.s, record.a, record.k, ...(record.d || []).flat()].join(' '));
}
export function matches(record, query) {
  const text = record._search || recordText(record);
  return searchTokens(query).every(token => text.includes(token));
}

export function mapUrl(point) {
  if (!Array.isArray(point) || point.length !== 2) return null;
  const [lat, lon] = point;
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}`;
}

export function facilityType(record) {
  return record.d?.find(([key]) => key === 'Facility type')?.[1] || '';
}

export function typeCounts(records) {
  const counts = new Map();
  for (const record of records) {
    const type = facilityType(record);
    if (type) counts.set(type, (counts.get(type) || 0) + 1);
  }
  return [...counts].sort(([a], [b]) => a.localeCompare(b, 'en-CA'));
}

export function nearbyNames(groups, value) {
  const words = searchTokens(value.replaceAll(',', ' '));
  if (!words.length) return [];
  return groups.filter(group => words.every(w => normalise(group.name).includes(w))).slice(0, 5);
}
