import test from 'node:test';
import assert from 'node:assert/strict';
import { located, clusters } from '../web/map-model.mjs';

test('only valid finite Canadian points are offered on the map', () => {
  assert.ok(located({point:[49,-123]}));
  for (const point of [null, undefined, [0,0],[-123,49],[49, NaN],['49',-123],[49,-123,10]]) {
    assert.equal(located({point}), false);
  }
});
test('clusters cross grid boundaries, separate at zoom and retain coincident records', () => {
  const rows = [[43,47],[45,49],[45,49],[150,150]].map(point => ({point}));
  const group = scale => clusters(rows, ([x,y]) => ({x:x*scale,y:y*scale})).map(g => g.rows);
  assert.deepEqual(group(1), [rows.slice(0,3), rows.slice(3)]);
  assert.deepEqual(group(30), [rows.slice(0,1), rows.slice(1,3), rows.slice(3)]);
});
