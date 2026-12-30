export const activities = {
  ice: {
    measures: [['Youth · prime', 'youth_prime_per_hour_cad'], ['Adult · prime', 'adult_prime_per_hour_cad'], ['Youth · other hours', 'youth_nonprime_per_hour_cad']],
    heading: 'One hour of ice', unit: 'hour', examples: ['Halifax','Vancouver'],
    note: 'Posted rates for a full sheet. Youth eligibility and prime hours vary by rink. A city rate can have exceptions.',
  },
  ski: {
    measures: [['Lowest posted', 'adult_day_lowest_posted_cad'], ['Highest posted', 'adult_day_highest_posted_cad']],
    heading: 'An adult ski day', unit: 'day', examples: ['Wentworth','Banff','Nakiska','RED Mountain','Whistler'],
    note: 'Regular adult full-day tickets. Weekday, weekend and online prices can differ. Some prices have no current season label.',
  },
  history: {
    measures: [['Youth · prime', 'youth_prime'], ['Adult · prime', 'adult_prime'], ['Youth · other hours', 'youth_nonprime'], ['Adult · other hours', 'adult_nonprime']],
    heading: 'Ice fees by year', examples: ['Kamloops','Kingston','Oakville'],
    note: 'Fee years come from municipal schedules. Proposed fees await approval. Posted fees may start later and can still change. Towns publishing several years of rates may show more increases than other towns.',
  },
  rentals: {
    measures: [['Adult · full day', 'adult_set_day_posted_cad'], ['Child · full day', 'child_set_day_posted_cad'], ['Adult · part day', 'adult_part_day_posted_cad']],
    heading: 'Ski equipment rentals', unit: 'day', examples: ['Wentworth','Shames'],
    note: 'Posted prices for skis, boots and usually poles. Check helmet fees, age limits and tax. A part day can mean a half day or an evening. A missing child price may mean the hill charges one rate for all ages.',
  },
  snowshoes: {
    measures: [['All lenders','all'], ['Listed as free','free'], ['By donation','donation'], ['Fee not stated','unknown'], ['Also lend skis','skis']],
    heading: 'Borrow snowshoes', examples: ['Halifax','Ottawa','Niagara Falls','Cape Breton'],
    note: 'Free loans may require a deposit, library card or ID. Check availability and location with the lender before you travel.',
  },
  clay: {
    measures: [['Monthly equivalent', 'per_month_compared_cad']],
    heading: 'A month of pottery', unit: 'month', examples: ['Langley','Halifax'],
    note: 'Lowest regular plan, converted to a monthly price by Meadow Trove with tax added where marked extra. Joining fees and deposits are excluded. Studio hours and firing terms vary.',
  },
}
export function identity(r) {
  return JSON.stringify([r.province, r.town ?? r.place, r.hill ?? r.studio ?? r.arena]).normalize('NFC').toLowerCase()
}
const normalized = s => s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'')
export function median(values) {
  const list = values.filter(Number.isFinite).sort((a,b)=>a-b)
  if (!list.length) return null
  return (list[Math.floor((list.length-1)/2)] + list[Math.floor(list.length/2)])/2
}
function terms(r) {
  return JSON.stringify([r.sales_tax ?? r.tax,r.who_gets_the_youth_rate,r.plan,r.period,r.kiln_firing,r.hours_a_month,r.seasonLabelled,
    r.child_ages,r.helmet,r.helmet_extra_posted_cad,r.older_price_page,r.notes])
}
function matches(r, province, words, fields) {
  if(province && r.province!==province) return false
  const search=normalized(fields.join(' '))
  return words.every(word=>search.includes(word))
}
const wordsOf=query=>normalized(query.trim()).split(/\s+/)
export function iceHistory(rows,{field,province='',query='',asOf}) {
  const groups=new Map(), words=wordsOf(query)
  for(const r of rows){
    if(r.rate!==field || !matches(r,province,words,[r.place,r.province])) continue
    const key=r.place+', '+r.province
    if(!groups.has(key)) groups.set(key,{name:key,fees:[]})
    const future=r.starts_on ? r.starts_on>asOf : r.fee_year>asOf.slice(0,4)
    const status=r.status==='proposed'?'Proposed':future?'Posted · future':'Posted'
    groups.get(key).fees.push({r,status})
  }
  for(const group of groups.values()) group.fees.sort((a,b)=>a.r.fee_year.localeCompare(b.r.fee_year))
  return [...groups.values()].sort((a,b)=>a.name.localeCompare(b.name,'en-CA'))
}
export function lenders(rows,{field,province='',query=''}) {
  const words=wordsOf(query)
  return rows.filter(r=>{
    if(!matches(r,province,words,[r.lender,r.town,r.province,r.type,r.conditions]))return false
    if(field==='skis') return r.lends_cross_country_skis==='yes'
    return field==='all' || r.free===({free:'yes',donation:'by donation',unknown:'not stated'})[field]
  }).sort((a,b)=>a.town.localeCompare(b.town,'en-CA')||a.lender.localeCompare(b.lender,'en-CA'))
}
export function nakiskaHoliday(r, season){
  return season==='2026-27' && r.hill==='Nakiska Ski Area' && r.province==='AB' &&
    r.adult_day_highest_posted_cad===169 && r.checked>='2026-12-28' && r.checked<='2027-01-03'
}
export function compare(rows, old, {kind, field, players=1, query='', province='', order='asc', season, priorSeason}) {
  const earlier=new Map((old||[]).map(row=>[identity(row),row]))
  const value=r=>Number.isFinite(r?.[field]) ? r[field]/(kind==='ice'?players:1) : null
  const found=[]
  const words=wordsOf(query)
  let missing=0
  for(const r of rows) {
    const prior=earlier.get(identity(r))
    earlier.delete(identity(r))
    const name=r.studio || r.hill || r.place
    const place=[r.arena || r.town,r.province].join(', ')
    if(!matches(r,province,words,[name,place,r.type,r.plan,r.who_gets_the_youth_rate]))continue
    const price=value(r), before=value(prior)
    if(price===null) missing++
    let reason=''
    if (!prior) reason='No earlier match'
    else if(price===null || before===null) reason='Rate unavailable in one or both editions'
    else if(kind==='ski' && field==='adult_day_highest_posted_cad' &&
      nakiskaHoliday(r,season)!==nakiskaHoliday(prior,priorSeason)) reason='Holiday pricing differs'
    else if(terms(prior)!==terms(r)) reason='Terms or labels changed'
    else if(r.checked && r.checked===prior.checked && price!==before) reason='Different figures for the same check date'
    const delta=reason ? null : (r[field]-prior[field])/(kind==='ice'?players:1)
    found.push({r,name,place,price,prior,before,delta,reason})
  }
  const byName=(a,b)=>a.name.localeCompare(b.name,'en-CA') || a.place.localeCompare(b.place,'en-CA')
  found.sort((a,b)=>{
    if(order==='name') return byName(a,b)
    if(order==='change') return (b.delta===null?-1:Math.abs(b.delta))-(a.delta===null?-1:Math.abs(a.delta)) || byName(a,b)
    if(a.price===null || b.price===null) return (a.price===null)-(b.price===null) || byName(a,b)
    return (a.price-b.price)*(order==='asc'?1:-1) || byName(a,b)
  })
  return {found,missing,unmatched:earlier.size,median:median(found.map(item=>item.price))}
}
