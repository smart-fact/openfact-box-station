/* The box station's page while a server decides. The box, the scale and the reader are simulated here, as on the page
   alone; every job and every answer is the server's. scale.cjs decides what is recorded. Nothing is counted. */
import {connection,shown,holds,cut} from './connect.cjs'
import {scale} from './scale.cjs'
const $=id=>document.getElementById(id)
const CONDITIONS=['Steady','Moving','Tag not read']
const NOTHING={on:false,tag:'',grams:0,condition:'Steady'}
const seconds=()=>performance.now()/1000

/* A tag as a person writes it. The lengths are those of the clipboard dock. */
function tag_of(text){
 const tag=text.toUpperCase().replace(/^TAG:/,'').replace(/[ :\-]/g,'')
 if(!/^[0-9A-F]+$/.test(tag)||![8,14,20].includes(tag.length))throw Error('A tag has 8, 14 or 20 digits from 0 to 9 and A to F.')
 return tag
}
function grams_of(text){
 const grams=Number(String(text).trim()||NaN)
 if(!Number.isInteger(grams)||grams<0||grams>999999)throw Error('Enter the weight in whole grams.')
 return grams
}

export function connected({redraw,idle}){
 let load={...NOTHING},rules=null,save=()=>{},weighed=null,trouble='',drawn='',state=null,again=0
 const asking=new Map()
 let holding=holds()
 const link=connection({kind:'box-station',name:'Box station',changed:draw,async opened(station,memory){
  const kept=await memory.get()||{}
  let saving=Promise.resolve(),scales=kept.scale
  save=()=>{const value=structuredClone({load,scale:scales});saving=saving.then(()=>memory.put(value)).catch(e=>{trouble=e.message})}
  load={...NOTHING,...kept.load};weighed=state=null;trouble='';asking.clear();holding=holds()
  rules=scale({kept:scales,save(now){scales=now;save()},clear(){holding=holds();station.clear()},
   record:(type,tag,weights)=>station.record(type,{code:tag&&{kind:'tag',value:tag},data:weights||{}}).then(()=>true,()=>false), // the page says why, and it is tried again
   ask(value){
    asking.set(value,(asking.get(value)||0)+1)
    station.ask({kind:'tag',value}).catch(()=>{}).finally(()=>{asking.set(value,asking.get(value)-1);draw()})
   }})
  fill()
 }})
 const active=()=>link.station?.state().state==='active'
 const reading=()=>[!load.on?'-':load.condition==='Tag not read'?'?':load.tag,load.on?load.grams:0,load.condition==='Moving'?'moving':'stable']

 /* Gives the scale's reading to the rules. Before approval, and after a revocation, there is nothing to record. */
 async function observe(empty=false){
  const [box,gross,settled]=reading()
  draw()
  if(!active())return
  const mine=rules,made=await mine.observe(box,gross,empty?'empty':settled)
  if(mine===rules){weighed=made;draw()}
 }
 function read(){
  const [box,gross,settled]=reading(),s=link.station.state(),row={box,name:'',words:'',tone:'other',unsure:false,lines:[],answer:null,confirmed:false,job:null}
  const fits=weighed&&weighed.box===box&&weighed.gross_g===gross&&(settled==='moving')===(weighed.scale==='SETTLING')
  Object.assign(row,fits&&s.state==='active'?weighed:{gross_g:gross,tare_g:null,net_g:null,scale:s.state==='active'?'':'NOT RECORDED'})
  if(box==='-')return {...row,status:'NO BOX',scale:'NO BOX'}
  if(box==='?')return {...row,status:'TAG NOT READ',tone:'warn'}
  const answer=link.station.answer(),code={kind:'tag',value:box},view=answer?.code.value===box?answer:{code,answer:null}
  return {...row,...shown(view,asking.get(box)>0,holding.see(code,view))}
 }

 function fill(){
  $('tag').value=load.tag;$('grams').value=load.grams||'';$('condition').value=load.condition
 }
 async function change(more){
  load={...load,...more};trouble='';save();fill()
  await observe()
 }
 async function put(tag,grams=0,condition='Steady'){
  const box={on:true,tag:tag_of(tag),grams:grams_of(grams),condition:known(condition)}
  await take_off() // also when it is off already: a page that was killed may have kept less than the rules did
  await change(box)
 }
 const known=name=>{if(!CONDITIONS.includes(name))throw Error('There is no scale condition '+name);return name}
 const take_off=()=>change({on:false,condition:'Steady'})
 const weigh=grams=>change({grams:grams_of(grams)})
 const condition=name=>change({condition:known(name)})
 async function tare(){
  if(!load.on||load.condition!=='Steady')throw Error('Put an empty box on the scale and wait for a steady weight.')
  trouble='';await observe(true)
 }
 const press=work=>()=>work().catch(e=>{trouble=e.message;draw()})
 CONDITIONS.forEach(name=>$('condition').add(new Option(name)))
 $('put').onclick=press(async()=>load.on?take_off():put($('tag').value,$('grams').value))
 $('grams').onchange=press(async()=>{if(load.on)await weigh($('grams').value)})
 $('condition').onchange=press(async()=>condition($('condition').value))
 $('confirm').onclick=press(tare)

 const grams=n=>n===null||n===undefined?'–':n.toLocaleString('en-GB')+' g'
 function draw(){
  document.body.classList.toggle('server',link.on)
  if(!link.on){rules=null;drawn='';return idle()}
  const s=link.station?.state(),open=Boolean(s)&&s.state!=='waiting'
  document.querySelectorAll('#served input,#served select,#served button').forEach(e=>e.disabled=!open)
  if(!open){
   $('sure').hidden=true;$('state').textContent='';$('details').textContent=''
   for(const id of ['net','gross','tared','scale'])$(id).textContent='–'
   $('message').textContent=s?'Waiting for approval at the server. Fingerprint '+s.fingerprint:link.trouble||'Opening.'
   return redraw()
  }
  const r=read()
  $('tag').disabled=load.on;$('condition').disabled=!load.on
  $('put').textContent=load.on?'Take the box off':'Put the box on'
  $('confirm').disabled=!load.on||load.condition!=='Steady'
  $('state').textContent=r.status;$('state').className=r.tone;$('sure').hidden=!(r.unsure&&r.tone==='held')
  $('details').textContent=[r.name,r.box.length>1&&r.name!==r.box&&'Tag '+r.box,s.place?s.place.bench+' · '+s.place.site:'No place yet'].filter(Boolean).join(' · ')
  $('net').textContent=r.net_g<0?'–':grams(r.net_g);$('gross').textContent=grams(r.gross_g);$('tared').textContent=grams(r.tare_g);$('scale').textContent=r.scale||'–'
  $('message').textContent=trouble||(s.state==='revoked'?'The server revoked this station. Nothing more is recorded.':r.scale==='CHECK TARE'?'The box weighs less than its tare. Confirm the tare again with the box empty.':r.words||(r.status==='TAG NOT READ'?'The scale has a box, and its tag is not read.':r.status==='NO BOX'?'Put a box on the scale: enter its tag and its weight.':''))
  const now=JSON.stringify(r);if(now!==drawn){drawn=now;redraw()}
 }
 setInterval(()=>{
  if(!link.on||!link.station)return
  const now=link.station.state().state
  if(now!==state||(rules.owed&&seconds()>again)){state=now;again=seconds()+5;observe()}
  draw()
 },250)

 function look(){
  const s=link.station?.state()
  if(!s)return {state:null,trouble:link.trouble||(link.on?'Opening.':null)}
  const {state,fingerprint,waiting,refused,sent}=s
  return {state,fingerprint,waiting,refused,sent,person:null,message:$('message').textContent,...(state==='waiting'?{}:read())}
 }
 const then=work=>async(...given)=>{if(!link.station)throw Error(link.trouble||'No server is set.');await work(...given);return look()}
 window.openfact={...link.hands,look,put:then(put),take_off:then(take_off),weigh:then(weigh),condition:then(condition),tare:then(tare)}
 return {get on(){return link.on},start(){draw();link.resume()},
  /* For the displays on the model: what the station shows, or the fingerprint while it waits. */
  scene(){const s=link.station?.state();return !s?null:s.state==='waiting'?{waiting:s.fingerprint}:read()}}
}
export {cut}
