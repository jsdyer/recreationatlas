import {activities,compare,iceHistory,lenders,nakiskaHoliday} from './model.mjs'
const $=id=>document.getElementById(id)
const money=new Intl.NumberFormat('en-CA',{style:'currency',currency:'CAD'})
const cash=n=>Number.isFinite(n)?money.format(n):'No rate'
const node=(tag,txt,cls)=>{
  const el=document.createElement(tag)
  if(txt!==undefined) el.textContent=txt
  if(cls) el.className=cls
  return el
}
const link=(text,url)=>{
  const a=node('a',text)
  a.href=url
  a.referrerPolicy='no-referrer'
  return a
}
const dataRoot='../data/prices/'
const get=async file=>{
  const res=await fetch(dataRoot+file)
  if(!res.ok) throw Error('Download failed')
  return res.json()
}
const options=(id,items)=>$(id).replaceChildren(...items.map(([name,val])=>new Option(name,val)))
let status,kind,activity,history,rows,old,edition,base,version=0,limit=12
const notice='This edition could not be loaded. Reload the page or open Meadow Trove below.'
const tax=r=>'Tax '+(r.tax ?? r.sales_tax)
function terms(r) {
  if(kind==='ice') return [r.who_gets_the_youth_rate,'Youth prime '+cash(r.youth_prime_per_hour_cad),'Adult prime '+cash(r.adult_prime_per_hour_cad),tax(r),
    r.place==='Vancouver'&&r.province==='BC'?'West End Rink has separate prices':''].filter(Boolean).join(' · ')
  if(kind==='ski') return [cash(r.adult_day_lowest_posted_cad)+' to '+cash(r.adult_day_highest_posted_cad),tax(r),r.seasonLabelled?'Labelled '+edition.season:'Undated or earlier season'].join(' · ')
  if(kind==='rentals')return [
    'Adult day '+cash(r.adult_set_day_posted_cad),
    Number.isFinite(r.child_set_day_posted_cad)?'Child day '+cash(r.child_set_day_posted_cad)+(r.child_ages?' ('+r.child_ages+')':''):'',
    Number.isFinite(r.adult_part_day_posted_cad)?'Adult part day '+cash(r.adult_part_day_posted_cad):'',
    'Helmet '+r.helmet+(Number.isFinite(r.helmet_extra_posted_cad)?' '+cash(r.helmet_extra_posted_cad):''),
    tax(r),r.notes].filter(Boolean).join(' · ')
  return [r.type,r.plan,cash(r.price_posted_cad)+' '+r.period,tax(r),r.hours_a_month!==''?r.hours_a_month+' hours/month':'','Kiln firing — '+r.kiln_firing].filter(Boolean).join(' · ')
}
const noMatches='No matches. Try another place or clear your filters.'
const isTimeline=()=>kind==='history'
const isDirectory=()=>kind==='snowshoes'
const splitIce=()=>kind==='ice'||isTimeline()
function showMore(count){
  $('more').hidden=count<=limit
  $('more').textContent='Show '+Math.max(0,Math.min(count-limit,24))+' more'
}
function source(r,text){
  const info=node('div',undefined,'line')
  info.append(link(text+' ↗',r.source),node('span','Checked '+r.checked))
  return info
}
function showFees(groups,players){
  const count=groups.reduce((n,g)=>n+g.fees.length,0)
  $('summary').textContent=count ? count+(count===1?' rate · ':' rates · ')+groups.length+' '+(groups.length===1?'municipality':'municipalities')+' · CAD per '+(players>1?'player per ':'')+'hour' : noMatches
  $('change').textContent='Future dates are relative to the saved edition on '+edition.date+'. A missing start date stays unknown.'
  for(const {name,fees} of groups.slice(0,limit)){
    const card=node('article')
    card.append(node('h3',name))
    const list=node('ol',undefined,'years')
    for(const {r,status} of fees){
      const row=node('li'),details=node('div'),cost=node('div',undefined,'cost')
      const label=node('span',status,'badge')
      if(r.status==='proposed')label.classList.add('proposed')
      details.append(label,node('p',r.starts_on?'Start date '+r.starts_on:'Start date not listed','terms'))
      if(r.note)details.append(node('p',r.note,'terms'))
      details.append(source(r,'Municipal source'))
      cost.append(node('strong',cash(r.price_per_hour_cad/players),'value'))
      if(players>1)cost.append(node('p',cash(r.price_per_hour_cad)+' ÷ '+players,'terms'))
      cost.append(node('p',tax(r),'town'))
      row.append(node('b',r.fee_year),details,cost)
      list.append(row)
    }
    card.append(list)
    $('price-results').append(card)
  }
  showMore(groups.length)
}
function showLenders(found){
  $('summary').textContent=found.length ? found.length+' '+(found.length===1?'lender':'lenders')+' · by town' : noMatches
  for(const r of found.slice(0,limit)){
    const card=node('article'), head=node('div',undefined,'topline')
    const fee={yes:'Free','by donation':'By donation','not stated':'Fee not stated'}[r.free]
    head.append(node('h3',r.lender),node('span',fee,'badge'))
    card.append(head,node('p',r.town+', '+r.province+' · '+r.type,'town'))
    if(r.page_read==='saved copy')card.append(node('p','Based on a saved page. Confirm with the lender.','diff'))
    const notes=[r.lends_cross_country_skis==='yes'?'Also lends cross-country skis':'',r.loan_length,r.conditions]
    card.append(node('p',notes.filter(Boolean).join(' · '),'terms'),source(r,'Loan details'))
    $('price-results').append(card)
  }
  showMore(found.length)
}
function render(reset=true){
  if(!rows) return
  if(reset) limit=12
  const players=splitIce()?$('players').valueAsNumber:1
  const panel=$('price-results')
  panel.replaceChildren()
  $('median').textContent=''
  $('change').textContent=''
  $('more').hidden=true
  if(!Number.isInteger(players)||players<1||players>999){
    $('summary').textContent='Choose a whole number of players from 1 to 999.'
    return
  }
  const field=$('rate').value
  const filters={field,province:$('province').value,query:$('search').value}
  $('headline').textContent=activity.heading+(players>1?' ÷ '+players+' players':'')
  if(isTimeline())return showFees(iceHistory(rows,{...filters,asOf:edition.date}),players)
  if(isDirectory())return showLenders(lenders(rows,filters))
  const {found,missing,median,unmatched}=compare(rows,old,{...filters,kind,players,order:$('order').value,season:edition.season,priorSeason:base?.season})
  const unit=players>1?'player per hour':field==='adult_part_day_posted_cad'?'part day':activity.unit
  const priced=found.length-missing
  $('summary').textContent=found.length ? priced+(priced===1?' price':' prices')+' · CAD per '+unit+(missing?' · '+missing+' unavailable':'') : noMatches
  $('median').textContent=median===null?'':'Median '+cash(median)
  if(old){
    const comparable=found.filter(v=>v.delta!==null)
    const changed=comparable.filter(v=>v.delta!==0)
    const differences=comparable.length ? 'Prices that differ between editions · '+changed.length+' of '+comparable.length+'. Orange ticks show earlier prices.' : 'No comparable prices in this selection.'
    $('change').textContent=differences+(unmatched?' Unmatched earlier listings across all regions · '+unmatched:'')
  }else{
    $('change').textContent=history.length===1?'First saved edition. Changes will appear when a new edition is available.':'Choose an earlier edition to compare like-for-like rates.'
  }
  const max=Math.max(1,...found.flatMap(x=>[x.price||0,x.delta===null?0:x.before]))
  for(const {r,name,place,price,prior,before,delta,reason} of found.slice(0,limit)){
    const card=node('article'), head=node('div',undefined,'topline'), title=node('div')
    title.append(node('h3',name),node('p',place,'town'))
    head.append(title,node('span',cash(price),'value'))
    card.append(head)
    if(price!==null){
      const bar=node('div',undefined,'bar'),fill=node('i')
      bar.setAttribute('aria-hidden','true')
      fill.style.width=(100*price/max)+'%'
      bar.append(fill)
      if(delta!==null){
        const tick=node('b')
        tick.style.left='min(calc(100% - 3px), '+(100*before/max)+'%)'
        bar.append(tick)
      }
      card.append(bar)
    }
    if(players>1 && price!==null)card.append(node('p',cash(r[field])+' ÷ '+players+' players per hour','terms'))
    if(old){
      const msg=delta===null ? reason : delta===0?'Same listed price':cash(Math.abs(delta))+(delta>0?' higher in this edition':' lower in this edition')
      const detail=node('p',msg,'diff')
      if(prior)detail.append(' · ',link('Earlier '+cash(before)+' (checked '+prior.checked+')',prior.source))
      card.append(detail)
    }
    if(kind==='ski' && nakiskaHoliday(r,edition.season)){
      card.append(node('p','The $169 high covers 25 Dec 2026 to 3 Jan 2027. Meadow Trove first recorded this holiday price on 28 Dec.','diff'))
    }
    if(kind==='ski' && r.province==='BC' && edition.season==='2026-27' && r.checked==='2026-12-29'){
      if(r.hill==='RED Mountain Resort'){
        card.append(node('p','Meadow Trove checked the ticket store by ski date on 29 Dec 2026. This correction starts the price history.','diff'))
      }
      if(r.hill==='Whistler Blackcomb' && r.adult_day_highest_posted_cad===367){
        const note=node('p','First listed on 29 Dec 2026. For 12–21 Feb 2027, Meadow Trove found $367 on the day or $265 four weeks ahead, before GST. ','diff')
        note.append(link('Prices by booking date ↗','https://ski.meadowtrove.com/cheapest-ways-to-ski/#whistler'))
        card.append(note)
      }
    }
    if(r.older_price_page)card.append(node('p','Older rates · '+r.older_price_page,'diff'))
    card.append(node('p',terms(r),'terms'),source(r,'Operator rates'))
    panel.append(card)
  }
  showMore(found.length)
}
function label(meta){
  const same=history.filter(h=>h.date===meta.date)
  return meta.date+(same.length>1?' #'+(same.indexOf(meta)+1):'')
}
async function load(){
  const run=++version
  rows=old=null
  $('summary').textContent='Opening the price archive…'
  for(const k of ['price-results','median','change','dates']) $(k).replaceChildren()
  for(const k of ['csv','previous','more']) $(k).hidden=true
  const index=Number($('edition').value)
  edition=history[index]
  const older=history.slice(0,index)
  if($('baseline').dataset.edition!==edition.file){
    options('baseline',older.map((h,i)=>[label(h),i]).reverse().concat([[older.length?'No comparison':'First edition','']]))
    $('baseline').dataset.edition=edition.file
    $('baseline').disabled=!older.length
  }
  base=isTimeline()||isDirectory()||$('baseline').value===''?null:history[Number($('baseline').value)]
  $('order').querySelector('[value=change]').disabled=!base
  if(!base && $('order').value==='change') $('order').value='asc'
  try{
    const [current,previous]=await Promise.all([get(edition.file),base?get(base.file):null])
    if(run!==version)return
    if(current.length!==edition.rows || (base&&previous.length!==base.rows))throw Error('Incomplete archive')
    rows=current
    old=previous
    const selected=$('province').value
    const regions=[...new Set(rows.map(r=>r.province))].sort()
    options('province',[['All regions',''],...regions.map(v=>[v,v])])
    if(regions.includes(selected))$('province').value=selected
    $('scope').textContent=activity.note+(isTimeline()||isDirectory()?'':' Bars scale to the highest rate in the filtered results.')
    if(edition.correction) $('scope').append(' '+edition.correction)
    else if(base?.correction) $('scope').append(' Earlier CSV · '+base.correction)
    $('dates').textContent='Edition saved '+edition.date+' · '+edition.rows+' rows · Operators checked '+edition.first+' to '+edition.latest+' · Archive last checked '+status.checkedAt.replace('T',' ').replace('Z',' UTC')+'.'
    $('csv').href=dataRoot+edition.csv
    $('csv').hidden=false
    if(base){$('previous').href=dataRoot+base.csv;$('previous').hidden=false}
    render()
  }catch{if(run===version)$('summary').textContent=notice}
}
function selectActivity(){
  if(!status)return
  const key=location.hash.slice(1)
  if(kind && !Object.hasOwn(activities,key))return
  kind=Object.hasOwn(activities,key)?key:'ice'
  activity=activities[kind]
  history=status.tables[kind].history
  for(const a of document.querySelectorAll('[data-kind]')){
    if(a.dataset.kind===kind)a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  $('headline').textContent=activity.heading
  $('search').value=''
  $('province').value=''
  $('players').value='1'
  $('split').hidden=!splitIce()
  $('sort').hidden=isTimeline()||isDirectory()
  $('versus').hidden=$('sort').hidden||history.length===1
  $('choose').textContent=isDirectory()?'Loan terms':isTimeline()?'Hourly rate':'Compare'
  $('order').value='asc'
  options('rate',activity.measures)
  $('rate').disabled=activity.measures.length===1
  options('edition',history.map((h,i)=>[label(h),i]).reverse())
  $('examples').replaceChildren()
  for(const title of [...activity.examples,...(splitIce()?['Split 15 ways']:[]),'Reset']){
    const button=node('button',title)
    button.type='button'
    button.onclick=()=>{
      if(title==='Reset')return selectActivity()
      if(title==='Split 15 ways') $('players').value='15'
      else {$('province').value='';$('search').value=title}
      render()
    }
    $('examples').append(button)
  }
  load()
}
$('filters').onsubmit=e=>e.preventDefault()
for(const id of ['search','players','province','rate','order'])$(id).oninput=()=>render()
for(const id of ['edition','baseline'])$(id).onchange=load
$('more').onclick=()=>{const seen=limit;limit+=24;render(false);const next=$('price-results').children[seen];if(next){next.tabIndex=-1;next.focus()}}
window.addEventListener('hashchange',selectActivity)
get('status.json').then(data=>{status=data;selectActivity()}).catch(()=>{$('summary').textContent=notice})
