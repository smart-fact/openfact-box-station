'use strict'
/* Tests of the built page in a real browser: CHROME=/path/to/chrome node bench/test-page.cjs
   The server is the one of the connection tests in openfact-core: OPENFACT_CORE, or openfact-core beside this repository.
   PICTURES names a folder to keep pictures in. */
const {test}=require('node:test')
const assert=require('node:assert/strict')
const fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const {browser,site,call}=require('../browser.cjs')
const repos=process.env.OPENFACT_REPOS||path.join(__dirname,'../..')
const {serve}=require(path.join(process.env.OPENFACT_CORE||path.join(repos,'openfact-core'),'station/check.cjs'))
const wait=ms=>new Promise(done=>setTimeout(done,ms)),A='01020305',B='01020306',PHONE=[390,844,2]
async function until(test,words){for(let i=0;i<400;i++){if(await test())return;await wait(50)}assert.fail(words)}

async function set(t){
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'of-page-')),s=await serve(0).listening,web=await site(path.join(__dirname,'dist/index.html')),chrome=browser(profile)
 t.after(async()=>{await chrome.close();web.close();s.close();fs.rmSync(profile,{recursive:true,force:true,maxRetries:20,retryDelay:100})})
 const tab=await chrome.tab(web.url),go=(name,...given)=>call(tab,name,...given)
 await until(()=>tab.run(`Boolean(document.querySelector('main canvas'))`),'the model is not drawn');await wait(500)
 return {s,tab,go,
  text:()=>tab.run('document.body.innerText'),
  shows:async status=>{await until(async()=>(await go('look')).status===status,'the station does not show '+status);return go('look')},
  join:async()=>{await go('connect',{server:s.url,code:s.code});s.state='active';await until(async()=>(await go('look')).state==='active','not active')},
  events:()=>[...s.events.values()].map(({event:e})=>[e.type,e.code?.value||null,...(e.type==='weight.read'?[e.data.net_g,e.data.gross_g,e.data.tare_g]:[])]),
  async picture(name,size){
   if(!process.env.PICTURES)return
   if(size)await tab.size(...size)
   await wait(300);await tab.picture(path.join(process.env.PICTURES,name+'.png'))
   if(size)await tab.size(1280,900)
  }}
}

test('with no server the page is as it was, with its sample boxes',{timeout:60000},async t=>{
 const {tab,go,text}=await set(t)
 assert.equal((await go('look')).state,null)
 assert.match(await text(),/Estimated parts/)
 assert.match(await text(),/Simulated readings · Export before closing the tab/)
 assert.deepEqual(tab.errors,[])
})
test('a connected station shows what the server says, records each steady weight once and counts nothing',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,events,picture}=await set(t)
 await go('connect',{server:s.url,code:s.code});await until(async()=>/Fingerprint/.test(await text()),'no fingerprint');await picture('box-page-waiting')
 assert.equal(await tab.run(`document.querySelector('#put').disabled`),true)
 s.state='active';await shows('NO BOX')
 assert.doesNotMatch(await text(),/1428\d|sample|demo|bracket|estimated|target|±|Box 00/i)
 assert.equal((await go('put','01 02 03',5)).error,'A tag has 8, 14 or 20 digits from 0 to 9 and A to F.')
 assert.equal((await go('put',B,1.5)).error,'Enter the weight in whole grams.')
 // As a person does it.
 await tab.run(`(document.querySelector('#tag').value='01:02:03:06',document.querySelector('#grams').value='640',document.querySelector('#put').click())`)
 await shows('READY');await until(async()=>(await go('look')).scale==='STEADY','the weight is not kept') // the answer may come before the event is on the disk
 assert.deepEqual((({status,name,net_g,tare_g,scale})=>[status,name,net_g,tare_g,scale])(await go('look')),['READY','Job 14284',640,0,'STEADY'])
 await tab.run(`document.querySelector('#confirm').click()`);await until(async()=>(await go('look')).tare_g===640,'the tare is not shown')
 await go('condition','Moving');assert.deepEqual((({net_g,scale})=>[net_g,scale])(await go('weigh',1700)),[null,'SETTLING'])
 await go('weigh',1760);await go('condition','Steady');assert.equal((await go('look')).net_g,1120)
 await go('weigh',1761);await go('condition','Moving');await go('condition','Steady')
 assert.equal((await go('weigh',600)).scale,'CHECK TARE')
 await go('weigh',1760)
 await until(()=>s.events.size===4,'the events were not sent');await wait(1500)
 assert.deepEqual(events(),[['job.presented',B],['weight.read',B,640,640,0],['weight.read',B,0,640,640],['weight.read',B,1120,1760,640]])
 await picture('box-page-ready');await picture('box-page-ready-phone',PHONE)
 const unread=await go('condition','Tag not read');assert.deepEqual([unread.status,unread.job],['TAG NOT READ',null])
 s.held=A;await go('put',A,900);await shows('HOLD')
 await until(()=>s.events.size===6,'the second box was not recorded')
 await picture('box-page-hold');await picture('box-page-hold-phone',PHONE)
 await go('network',false);await until(async()=>(await go('look')).unsure,'the hold still looks confirmed');await wait(400)
 assert.match((await shows('HOLD')).words,/^Inspection hold\. Last answer at \d\d:\d\d\.$/);assert.match(await text(),/HOLD\s+NOT CONFIRMED/)
 await picture('box-page-hold-not-confirmed');await picture('box-page-hold-not-confirmed-phone',PHONE)
 await go('network',true);await until(async()=>!(await go('look')).unsure,'the hold is not confirmed again')
 await go('take_off');await shows('NO BOX')
 assert.deepEqual([s.wrong,tab.errors],[[],[]])
})
test('without the server nothing is ready, also after a reload, and nothing is lost or recorded twice',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,events,picture}=await set(t)
 await join();await go('put',B,640);await go('tare');await go('weigh',1760);await shows('READY');await until(()=>s.events.size===4,'not recorded')
 await go('network',false)
 assert.match((await shows('NOT CONFIRMED')).words,/^Last answer at \d\d:\d\d: ready\./)
 await go('weigh',1900);await until(async()=>(await go('look')).waiting===1,'the weight was not kept')
 await picture('box-page-not-confirmed');await picture('box-page-not-confirmed-phone',PHONE)
 s.silent=true;s.batch=()=>s.refuse(503,'unavailable','Not now.')
 await tab.reload();await until(async()=>(await go('look').catch(()=>({}))).state==='active','the station is not open again')
 const after=await shows('NOT CONFIRMED');await wait(800)
 assert.deepEqual([(await go('look')).net_g,after.confirmed],[1260,false])
 assert.doesNotMatch(await text(),/READY/)
 s.silent=false;s.batch=null
 await shows('READY');await until(()=>s.events.size===5,'what waited was not sent')
 await wait(2500);assert.deepEqual(events().slice(4),[['weight.read',B,1260,1900,640]])
 assert.deepEqual(tab.errors,[])
})
test('long labels, a revocation, and the page on its own again',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,events,picture}=await set(t)
 await join()
 await tab.run(`(window.kept=window.fetch,window.fetch=async(...a)=>{const r=await kept(...a);if(!String(a[0]).endsWith('/status'))return r
  const b=await r.json();b.job={label:'Job 14284 for the long workbench in the far corner of the second hall',lines:[]}
  b.words=('Cut the frame rails and check each against the drawing before the next one is cut. '.repeat(3)).slice(0,200);return new Response(JSON.stringify(b),r)},1)`)
 await go('put','0102030405060708090A',999999);await shows('READY');await wait(500)
 await picture('box-page-long');await picture('box-page-long-phone',PHONE)
 await tab.size(...PHONE);await wait(200);assert.equal(await tab.run('document.documentElement.scrollWidth<=innerWidth'),true);await tab.size(1280,900)
 const n=events().length
 s.state='revoked';await shows('NOT CONFIRMED')
 assert.match(await text(),/revoked this station/)
 assert.equal((await go('weigh',1200)).scale,'NOT RECORDED');await wait(500);assert.equal(events().length,n)
 await go('disconnect')
 assert.match(await text(),/Estimated parts/)
 assert.deepEqual(tab.errors,[])
})
