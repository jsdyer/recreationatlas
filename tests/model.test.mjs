import test from 'node:test';
import assert from 'node:assert/strict';
import { matches, normalise, typeCounts, nearbyNames } from '../web/model.mjs';
test('matches all terms regardless of case and accent', () => {
  const row = { t: 'Montréal Public Art', s: 'Patrick Coutu', a: 'Montréal', k: 'Source', d: [] };
  assert.equal(matches(row, 'montreal coutu'), true);
  assert.equal(matches(row, 'montreal toronto'), false);
  assert.equal(matches(row, ''), true);
});
test('treats markup as plain searchable text', () => {
  assert.equal(matches({ t: '<img>', d: [] }, '<img>'), true);
  assert.equal(normalise('Québec'), 'quebec');
});

test('type counts use exact published labels and community search ignores accents', () => {
  const list = ['Park', 'Park', 'Skate park'].map(label => ({ d: [['Facility type', label]] }));
  assert.deepEqual(typeCounts([...list, {}]), [['Park', 2], ['Skate park', 1]]);
  const montreal = { name: 'Montréal, QC' };
  assert.deepEqual(nearbyNames([montreal, {name:'Langley, BC'}], 'montreal qc'), [montreal]);
});
