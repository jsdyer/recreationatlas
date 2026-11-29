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
