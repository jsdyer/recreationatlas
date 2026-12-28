export const activities = {
  ice: {
    measures: [['Youth · prime', 'youth_prime_per_hour_cad'], ['Adult · prime', 'adult_prime_per_hour_cad'], ['Youth · other hours', 'youth_nonprime_per_hour_cad']],
    heading: 'One hour of ice', unit: 'hour', examples: ['Halifax','Vancouver'],
    note: 'Posted rates for a full sheet. Youth eligibility and prime hours vary by rink. A city rate can have exceptions.',
  },
  ski: {
    measures: [['Lowest posted', 'adult_day_lowest_posted_cad'], ['Highest posted', 'adult_day_highest_posted_cad']],
    heading: 'An adult ski day', unit: 'day', examples: ['Wentworth','Banff'],
    note: 'Regular adult full-day tickets. Weekday, weekend and online prices can differ. Some prices have no current season label.',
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
  return JSON.stringify([r.sales_tax ?? r.tax,r.who_gets_the_youth_rate,r.plan,r.period,r.kiln_firing,r.hours_a_month,r.seasonLabelled])
}
export function compare(rows, old, {kind, field, players=1, query='', province='', order='asc'}) {
  const earlier=new Map((old||[]).map(row=>[identity(row),row]))
  const value=r=>Number.isFinite(r?.[field]) ? r[field]/(kind==='ice'?players:1) : null
  const found=[]
  const words=normalized(query.trim()).split(/\s+/)
  let missing=0
  for(const r of rows) {
    const prior=earlier.get(identity(r))
    earlier.delete(identity(r))
    const name=r.studio || r.hill || r.place
    const place=[r.arena || r.town,r.province].join(', ')
    if(province && r.province!==province) continue
    const search=normalized([name,place,r.type,r.plan,r.who_gets_the_youth_rate].join(' '))
    if(!words.every(word=>search.includes(word))) continue
    const price=value(r), before=value(prior)
    if(price===null) missing++
    let reason=''
    if (!prior) reason='No earlier match'
    else if(price===null || before===null) reason='Rate unavailable in one or both editions'
    else if(terms(prior)!==terms(r)) reason='Terms or labels changed'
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
