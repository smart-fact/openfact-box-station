'use strict'
/* The box station's page as the station in the connection tests of openfact-core. README.md has the whole command. A box
   that is presented again is taken off first, because one that stays there is not presented twice. */
const path=require('node:path')
const {browser,site,call,obey}=require('../browser.cjs')
const wait=ms=>new Promise(done=>setTimeout(done,ms))

async function main(server,folder){
 const web=await site(path.join(__dirname,'dist/index.html'),47837)
 const tab=await browser(path.join(folder,'profile')).tab(web.url)
 for(let i=0;i<100&&(await call(tab,'look')).trouble;i++)await wait(50)
 const events=async()=>{const v=await call(tab,'look');return v.sent+v.waiting+v.refused}
 await obey({
  enrol:({code})=>call(tab,'connect',{server,code}),
  async present({code,bay}){
   if(bay!==null)return {cannot:'this station has no bays'}
   if(code.kind!=='tag')return {cannot:'this station cannot read a barcode'}
   const before=await events()
   await call(tab,'put',code.value,1520,'Moving') // a steady weight is an event of its own
   for(let i=0;i<100;i++,await wait(100))if(await events()>before)return {}
   return {error:'the box station did not record it'}
  },
  look:({bay})=>bay===null?call(tab,'look'):{cannot:'this station has no bays'}
 })
}
main(...process.argv.slice(2))
