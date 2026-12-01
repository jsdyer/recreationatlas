const zone = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Toronto', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
});
export function torontoNow(now = new Date()) {
  const fields = Object.fromEntries(zone.formatToParts(now).map(({type, value}) => [type, value]));
  return {date: [fields.year, fields.month, fields.day].join('-'), minute: Number(fields.hour) * 60 + Number(fields.minute)};
}
export function timeLabel(minutes) {
  return [Math.floor(minutes / 60), minutes % 60].map(n => String(n).padStart(2, '0')).join(':');
}
export function matches(row, venue, {category, date, timing, query}, now) {
  const [start, end, , kind, title] = row;
  if (category && category !== kind) return false;
  if (timing !== 'all' && (date !== now.date || end <= now.minute)) return false;
  if (timing === 'now' && start > now.minute) return false;
  const text = [title, ...venue].join(' ').toLocaleLowerCase('en-CA');
  return query.toLocaleLowerCase('en-CA').trim().split(/\s+/).every(term => text.includes(term));
}
