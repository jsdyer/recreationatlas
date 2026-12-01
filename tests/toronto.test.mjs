import test from 'node:test';
import assert from 'node:assert/strict';
import {matches, torontoNow, timeLabel} from '../web/toronto-model.mjs';

test('Toronto time crosses UTC midnight and observes daylight saving', () => {
  assert.deepEqual(torontoNow(new Date('2026-07-02T02:30:00Z')), {date:'2026-07-01',minute:1350});
  assert.deepEqual(torontoNow(new Date('2026-12-02T02:30:00Z')), {date:'2026-12-01',minute:1290});
});
test('now includes start, excludes end, and checks day and facility', () => {
  const row = [600,720,'20','Swim','Lane Swim'], venue = ['Named Pool','McCaul Street','Toronto'];
  const args = {category:'Swim',date:'2026-12-01',timing:'now',query:'mccaul lane'};
  for (const [minute, expected] of [[599,false],[600,true],[719,true],[720,false]]) {
    assert.equal(matches(row,venue,args,{date:args.date,minute}), expected);
  }
  assert.equal(matches(row,venue,args,{date:'2026-12-02',minute:650}), false);
  assert.equal(timeLabel(605),'10:05');
});
