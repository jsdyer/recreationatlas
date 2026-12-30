import test from 'node:test'
import assert from 'node:assert/strict'
import {compare,median,activities,iceHistory,lenders} from '../web/prices/model.mjs'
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
test('a revised price on the same check date has no numeric change',()=>{
  const a={...first,checked:'2026-12-22'}, b={...a,[field]:150}
  const revised=compare([b],[a],cfg).found[0]
  assert.equal(revised.delta,null)
  assert.match(revised.reason,/same check date/)
  assert.equal(compare([{...b,checked:'2027-01-01'}],[a],cfg).found[0].delta,2)
})
test('absent monthly equivalent stays visible without becoming zero',()=>{
  const row={town:'Kelowna',studio:'Studio',province:'BC',per_month_compared_cad:''}
  const d=compare([row],null,{kind:'clay',field:'per_month_compared_cad'})
  assert.equal(d.median,null)
  assert.equal(d.missing,1)
  assert.equal(d.found.length,1)
})
test('fee year, start, proposal and edition date stay separate',()=>{
  const fee={place:'Kamloops',province:'BC',rate:'adult_prime',fee_year:'2026',starts_on:'',status:'posted'}
  const rows=[{...fee,fee_year:'2028',status:'proposed'},fee,
    {...fee,fee_year:'2027',starts_on:'2027-01-02'}, {...fee,rate:'youth_prime'},
    {...fee,province:'NS'}, {...fee,fee_year:'2029'}]
  const filter={field:'adult_prime',asOf:'2027-01-01',province:'BC'}
  const groups=iceHistory(rows,filter)
  assert.equal(groups.length,1)
  assert.deepEqual(groups[0].fees.map(x=>[x.r.fee_year,x.status]),[
    ['2026','Posted'],['2027','Posted · future'],['2028','Proposed'],['2029','Posted · future']])
  assert.equal(iceHistory(rows,{...filter,asOf:'2027-01-02'})[0].fees[1].status,'Posted')
})
test('loan conditions distinguish free, donation and unknown. Ski loans are optional',()=>{
  const a={lender:'Library',town:'Montréal',province:'QC',free:'not stated',lends_cross_country_skis:'yes'}
  const b={...a,free:'by donation',lends_cross_country_skis:'no'}
  const c={...a,free:'yes',lends_cross_country_skis:'no'}
  for (const [field,row] of [['unknown',a],['donation',b],['free',c],['skis',a]]){
    assert.deepEqual(lenders([a,b,c],{field,query:'montreal'}),[row])
  }
})
test('ski rentals distinguish missing from free, and avoid differences when conditions change',()=>{
  const field='child_set_day_posted_cad'
  const r={hill:'Hill',town:'Town',province:'BC',child_ages:'4–12',[field]:0}
  const data=compare([r,{...r,hill:'Second',[field]:''}],[{...r,child_ages:'6–12',[field]:10}],{kind:'rentals',field})
  assert.equal(data.median,0)
  assert.equal(data.missing,1)
  assert.equal(data.found[0].delta,null)
})
test('Nakiska holiday high cannot be presented as a regular increase',()=>{
  const field='adult_day_highest_posted_cad'
  const row={hill:'Nakiska Ski Area',town:'Kananaskis Village',province:'AB',checked:'2026-12-28',[field]:169}
  const prior={...row,checked:'2026-12-27',[field]:158}
  const opts={field,kind:'ski',season:'2026-27',priorSeason:'2026-27'}
  assert.equal(compare([row],[prior],opts).found[0].delta,null)
  assert.equal(compare([{...row,hill:'Elsewhere'}],[{...prior,hill:'Elsewhere'}],opts).found[0].delta,11)
})
