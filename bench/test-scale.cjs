'use strict'
/* The cases of scale.json on scale.cjs. */
const assert=require('node:assert/strict'),{scale}=require('./scale.cjs')
async function main(){
 for(const {about,steps,recorded} of require('../scale.json')){
  const got=[];let full=false,kept=null
  const start=()=>scale({ask(){},clear(){},kept,save(now){kept=now},record:async(type,tag,w)=>{if(!full)got.push([type,tag,...(w?[w.net_g,w.gross_g,w.tare_g]:[])]);return !full}})
  let s=start()
  for(const step of steps)if(step==='restart')s=start();else if(typeof step==='string')full=step==='full';else{await s.observe(...step);assert.equal(s.owed,full)}
  assert.deepEqual(got,recorded,about);console.log('passed '+about)
 }
}
main()
