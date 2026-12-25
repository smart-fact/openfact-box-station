'use strict'
/* What a connected box station records, and which tag it asks the server about. ../scale.py is the same for the
   Raspberry Pi and says more; ../scale.json has the cases for both. */
const JITTER=2

/* record(type, tag, weights) answers a promise of whether it was recorded. kept is what save() was last given. */
function scale({record,ask,clear,kept,save=()=>{}}){
 let {tag,weighed,loaded,presented,tares}=structuredClone(kept||{tag:null,weighed:null,loaded:null,presented:true,tares:{}})
 let asked=null,owed=false,before=JSON.stringify(kept)
 async function observe(...given){
  try{return await see(...given)}finally{
   const now={tag,weighed,loaded,presented,tares},text=JSON.stringify(now)
   if(text!==before){before=text;save(JSON.parse(text))}
  }
 }
 async function see(box,gross,state='stable'){
  if(!Number.isInteger(gross)||gross<0||!['stable','moving','empty'].includes(state))throw Error('Enter the weight in whole grams.')
  owed=false
  const known=box!=='-'&&box!=='?'
  if(box==='-'&&(gross<=JITTER||(loaded!==null&&gross*2<loaded))){
   if(tag)clear()
   tag=weighed=loaded=asked=null
   return {box:'-',gross_g:gross,tare_g:null,net_g:null,scale:'NO BOX'}
  }
  if(known&&box!==tag){tag=box;weighed=loaded=null;presented=false}
  if(known&&box!==asked){asked=box;ask(box)}
  if(known&&!presented){presented=await record('job.presented',box,null);owed=!presented}
  if(state==='moving')return {box:known?box:'?',gross_g:gross,tare_g:null,net_g:null,scale:'SETTLING'}
  loaded=gross
  if(known&&state==='empty')tares[box]=gross
  const tare=tares[box]||0,code=known?box:null,weights={net_g:gross-tare,gross_g:gross,tare_g:tare}
  if(weights.net_g<0)return {box:known?box:'?',...weights,scale:'CHECK TARE'}
  const same=weighed&&Math.abs(gross-weighed.gross)<=JITTER&&(code===null||(code===weighed.code&&tare===weighed.tare))
  if(!same){if(await record('weight.read',code,weights))weighed={code,gross,tare};else owed=true}
  return {box:known?box:'?',...weights,scale:'STEADY'}
 }
 let last=Promise.resolve()
 return {observe(...given){const mine=last.then(()=>observe(...given));last=mine.catch(()=>{});return mine},get owed(){return owed}}
}
module.exports={scale}
