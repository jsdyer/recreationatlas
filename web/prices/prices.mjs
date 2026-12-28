import {activities,compare} from './model.mjs'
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
  return [r.type,r.plan,cash(r.price_posted_cad)+' '+r.period,tax(r),r.hours_a_month!==''?r.hours_a_month+' hours/month':'','Kiln firing — '+r.kiln_firing].filter(Boolean).join(' · ')
}
function render(reset=true){
  if(!rows) return
  if(reset) limit=12
  const players=kind==='ice'?$('players').valueAsNumber:1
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
  const {found,missing,median,unmatched}=compare(rows,old,{kind,field,players,order:$('order').value,province:$('province').value,query:$('search').value})
  const unit=players>1?'player per hour':activity.unit
  $('headline').textContent=activity.heading+(players>1?' ÷ '+players+' players':'')
  $('summary').textContent=found.length? (found.length-missing)+' prices in '+found.length+' matches · CAD per '+unit+(missing?' · '+missing+' unavailable':'') : 'No matches. Try another place or clear your filters.'
  $('median').textContent=median===null?'':'Median '+cash(median)
  if(old){
    const comparable=found.filter(v=>v.delta!==null)
    const changed=comparable.filter(v=>v.delta!==0)
    $('change').textContent=changed.length+' changed among '+comparable.length+' comparable matches. Orange ticks show earlier rates. '+unmatched+' earlier listings absent from this full edition.'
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
      const msg=delta===null ? reason : delta===0?'No change':(delta>0?'Up ':'Down ')+cash(Math.abs(delta))
      const detail=node('p',msg,'diff')
      if(prior)detail.append(' · ',link('Earlier '+cash(before)+' (checked '+prior.checked+')',prior.source))
      card.append(detail)
    }
    const info=node('div',undefined,'line')
    info.append(link('Operator rates ↗',r.source),node('span','Checked '+r.checked))
    card.append(node('p',terms(r),'terms'),info)
    panel.append(card)
  }
  $('more').hidden=found.length<=limit
  $('more').textContent='Show '+Math.min(found.length-limit,24)+' more'
}
function label(meta){
  const same=history.filter(h=>h.date===meta.date)
  return meta.date+(same.length>1?' #'+(same.indexOf(meta)+1):'')+' · '+meta.rows+' rows'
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
  base=$('baseline').value===''?null:history[Number($('baseline').value)]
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
    $('scope').textContent=activity.note+' Bars scale to the highest rate in the filtered results.'
    $('dates').textContent='Edition saved '+edition.date+' · Operators checked '+edition.first+' to '+edition.latest+' · Archive last checked '+status.checkedAt.replace('T',' ').replace('Z',' UTC')+'.'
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
  $('split').hidden=kind!=='ice'
  $('order').value='asc'
  options('rate',activity.measures)
  $('rate').disabled=activity.measures.length===1
  options('edition',history.map((h,i)=>[label(h),i]).reverse())
  $('examples').replaceChildren()
  for(const title of [...activity.examples,...(kind==='ice'?['Split 15 ways']:[]),'Reset']){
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
