import test from 'node:test';
import assert from 'node:assert/strict';
import { directory, find, miles, sourceLink } from '../web/ridb-model.mjs';
import { located } from '../web/map-model.mjs';

const rows = directory({
  states: { OR: 'Oregon' }, activities: { 91:'CLIMBING' }, agencies: { 92:'Land Agency' },
  rows: [
    ['1', 'Hidden Mountain', 'Rec Area', 42, -123, '', 'OR', [], [], false, '', 0, ''],
    ['2', 'Café Camp', 'Campground', 42, -123.1, 'Spring', 'OR', ['91'], ['92'], true, '1', 8, ''],
    ['3', 'No address', 'Permit', null, null, '', '', [], [], false, '', 0, ''],
    ['4', 'Tropical', 'Facility', 18, -65, '', '', [], [], false, '', 0, '']
  ]
});
test('search new activities, parent name and geography together', () => {
  const result = find(rows, { q: 'HIDDEN cafe Oregon', activity: '91', state: 'OR', type: 'Campground',
    reserve: true, agency: '92' });
  assert.deepEqual(result, [rows[1]]);
  assert.equal(result[0].labels[0], 'Climbing');
  assert.equal(sourceLink(result[0])[1], 'https://www.recreation.gov/camping/campgrounds/2');
  assert.match(sourceLink(rows[0])[1], /Hidden%20Mountain$/);
  assert.equal(find(rows, { state: 'unknown' }).length, 2);
  assert.equal(find(rows, { q: 'missing' }).length, 0);
});
test('nearby excludes centre and records without coordinates', () => {
  assert.deepEqual(find(rows, { origin: rows[0], radius: 10 }).map(r => r.id), ['2']);
  assert.equal(find(rows, { origin: rows[0], radius: 3 }).length, 0);
  assert.ok(miles([45, 0], [46, 0]) > 69 && miles([45, 0], [46, 0]) < 70);
  assert.equal(located(rows[3]), true);
  assert.equal(located({ point: rows[3].point }), false);
  assert.equal(located(rows[2]), false);
});
