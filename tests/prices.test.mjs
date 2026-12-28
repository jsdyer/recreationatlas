import test from 'node:test'
import assert from 'node:assert/strict'
import {compare,median,activities} from '../web/prices/model.mjs'
const field=activities.ice.measures[0][1]
const first={place:'Montréal',arena:'North',province:'QC',tax:'included',who_gets_the_youth_rate:'local',[field]:120}
const other={...first,place:'Toronto',province:'ON',[field]:60}
const cfg={kind:'ice',field,players:15}
test('median, accent-insensitive search, ice split and new listing',()=>{
  const data=compare([first,other],null,cfg)
  assert.equal(data.median,6)
  assert.equal(median([null,0,2,4]),2)
  assert.equal(compare([other,first],null,{...cfg,query:'montreal'}).found[0].price,8)
  assert.equal(compare([first,other],null,{...cfg,province:'ON'}).found.length,1)
})
test('match across reorder, detect changes, distinguish absence and terms',()=>{
  const d=compare([other,{...first,[field]:135}],[first,other,{...other,arena:'Second'}],{...cfg,order:'change'})
  assert.equal(d.found[0].delta,1)
  assert.equal(d.unmatched,1)
  for (const prior of [{...first,tax:'extra'},{...first,arena:'Elsewhere'},{...first,[field]:''}]) {
    assert.equal(compare([first],[prior],cfg).found[0].delta,null)
  }
})
test('absent monthly equivalent stays visible without becoming zero',()=>{
  const row={town:'Kelowna',studio:'Studio',province:'BC',per_month_compared_cad:''}
  const d=compare([row],null,{kind:'clay',field:'per_month_compared_cad'})
  assert.equal(d.median,null)
  assert.equal(d.missing,1)
  assert.equal(d.found.length,1)
})
