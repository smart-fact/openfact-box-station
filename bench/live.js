import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
import {connected,cut} from './connected.js'
const $=id=>document.getElementById(id), profiles=models.profiles
let amounts,tares,previous,current,history,expanded=false,render=()=>{},home=()=>{}
// A server is something a person chooses. Then connected.js reads the box and decides what is shown.
const server=connected({redraw:()=>render(),idle(){reset()}})
function reset(){
 amounts={'007':11,'008':8};tares={'007':640,'008':590}
 previous=null;history=[];expanded=false;$('lift').textContent='Explode view'
 $('profile').value='007';$('issue').value='0';observe()
}
function observe(tared=false){
 const id=$('profile').value,p=profiles[id],n=amounts[id]||0,issue=$('issue').value
 const gross=p?p.tare+p.unit*n+(issue==='24'?24:0):id==='?'?720:0
 if(tared)tares[id]=gross
 const net=p?gross-tares[id]:null
 let qty=null,delta=null,status,info
 if(!p){status=id==='?'?'UNKNOWN':'NO BOX';info='Place a recognised tote to start a new comparison.'}
 else if(issue==='moving'){status='SETTLING';info='Wait for a steady reading. The last accepted weight stays unchanged.'}
 else{
  const nearest=Math.round(net/p.unit)
  if(Math.abs(net-nearest*p.unit)>p.tolerance){
   status='CHECK';info='Outside the sample tolerance. Inspect the tote before accepting a count.'
  }else{
   qty=nearest
   if(previous!==null&&!tared)delta=net-previous
   previous=net
   status=tared?'TARED':qty===p.target?'TARGET':qty>p.target?'OVER':'ACTIVE'
   info=tared?'Empty tote recorded. The next change starts at zero.':qty===p.target?'Target mass reached. Confirm the parts by inspection.':qty>p.target?'Above the target. Check for extra parts.':qty===0?'The tote is empty. You can now confirm the tare.':(p.target-qty)+' more needed. Try adding a part or changing the scale condition.'
  }
 }
 const weight=g=>g===null?'–':g.toLocaleString('en-GB')+' g'
 $('state').textContent=status;$('state').className=['ACTIVE','TARED','TARGET'].includes(status)?'':'warn'
 $('details').textContent=p?'Job '+p.job+' · '+p.unit+' g each · ±'+p.tolerance+' g · Tare '+tares[id]+' g':'Identity required before applying a tare.'
 $('qty').textContent=qty===null?'–':qty+' / '+p.target
 $('net').textContent=weight(net);$('gross').textContent=weight(gross)
 $('delta').textContent=(delta>0?'+':'')+weight(delta);$('message').textContent=info
 $('issue').disabled=!p;$('tare').disabled=!p||n!==0||issue!=='0'
 $('remove').disabled=$('empty').disabled=!p||n===0
 $('add').disabled=!p||n>=24;$('fill').disabled=!p||n===p.target
 history.unshift([id,p?.job||'',gross,tares[id]??'',net,qty,p?.target??'',delta,status])
 $('log').innerText=history.slice(0,2).map(a=>[a[0],a[2]+' g gross',a[8]].join(' · ')).join('\n')
 current={id,p,n,status,qty,net,delta};render()
}
$('profile').onchange=()=>{previous=null;$('issue').value='0';observe()}
$('issue').onchange=()=>observe()
for(const action of ['add','remove','fill','empty']){
 $(action).onclick=()=>{
  const id=$('profile').value
  amounts[id]=({add:amounts[id]+1,remove:amounts[id]-1,fill:profiles[id].target,empty:0})[action]
  observe()
 }
}
$('tare').onclick=()=>observe(true)
$('reset').onclick=()=>{reset();home()}
$('save').onclick=()=>{
 const csv=['box,job,gross_g,tare_g,net_g,parts,target,change_g,status',...history.slice().reverse().map(a=>a.join(','))].join('\r\n')
 const a=document.createElement('a');a.download='box-trial.csv';a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
if(server.on)server.start();else reset()
async function start(){
 const viewer=document.querySelector('main'),renderer=new T.WebGLRenderer({alpha:true,antialias:true})
 viewer.append(renderer.domElement);renderer.setPixelRatio(Math.min(devicePixelRatio,2))
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,10)
 const controls=new OrbitControls(camera,renderer.domElement)
 scene.environment=new T.PMREMGenerator(renderer).fromScene(new RoomEnvironment()).texture
 scene.environmentIntensity=.65
 const light=new T.DirectionalLight(0xffffff,1.9);light.position.set(1,3,2);scene.add(light,new T.HemisphereLight(0xffffff,0xaabbbb,.7))
 const bytes=Uint8Array.from(atob(models.model),c=>c.charCodeAt(0))
 const data=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 const model=(await new GLTFLoader().parseAsync(data,'')).scene
 scene.add(model)
 const tote=new T.Group(),deck=new T.Group(),parts=[]
 for(const o of [...model.children]){
  if(/^(Label_|Readout_)/.test(o.name))o.visible=false
  if(/^Box_/.test(o.name))tote.add(o)
  if(/^(Grip_|Pad_|Weighing_deck_)/.test(o.name))deck.add(o)
  if(/^Bracket_/.test(o.name)){tote.add(o);parts.push(o)}
 }
 model.add(tote,deck)
 for(const o of [...parts]){
  const copy=o.clone();copy.position.z-=.128;tote.add(copy);parts.push(copy)
 }
 function panel(parent,x,y,z,w,h){
  const c=document.createElement('canvas');c.width=792;c.height=Math.round(792*h/w)
  const ctx=c.getContext('2d'),tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace
  const panel=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:tex}))
  panel.position.set(x,y,z);parent.add(panel)
  /* While a server decides, text is cut and not squeezed. Hold is dark, and what is not confirmed is hatched. */
  function served(a,b,tone='',unsure=false){
   const w=c.width,h=c.height,middle=h*.75,width=t=>ctx.measureText(t).width
   ctx.fillStyle='#f8f7ef';ctx.fillRect(0,0,w,h);ctx.textBaseline='middle';ctx.textAlign='center'
   if(tone){ctx.fillStyle={ready:'#a9dcc4',held:'#13191f',warn:'#ff6957'}[tone]||'#f8f7ef';ctx.fillRect(0,h/2,w,h/2)}
   if(tone==='unsure'){
    ctx.save();ctx.beginPath();ctx.rect(0,h/2,w,h/2);ctx.clip();ctx.strokeStyle='#13191f';ctx.lineWidth=5;ctx.beginPath()
    for(let x=-h/2;x<w;x+=26){ctx.moveTo(x,h);ctx.lineTo(x+h/2,h/2)}
    ctx.stroke();ctx.restore()
   }
   ctx.fillStyle='#13191f';ctx.font='bold 84px Arial';ctx.fillText(cut(a,740,width),w/2,h*.26)
   ctx.font='bold 76px Arial';b=cut(b,740,width)
   if(tone==='unsure'&&b){ctx.fillStyle='#f8f7ef';ctx.fillRect(w/2-width(b)/2-14,h*.58,width(b)+28,h*.34);ctx.fillStyle='#13191f'}
   if(tone==='held')ctx.fillStyle='white'
   if(tone==='held'&&unsure){ // a hold that could not be confirmed since
    ctx.fillText(b,130,middle);ctx.fillStyle='#f8f7ef';ctx.fillRect(255,h*.6,w-285,h*.3)
    ctx.fillStyle='#13191f';ctx.font='bold 56px Arial';ctx.fillText('NOT CONFIRMED',255+(w-285)/2,middle,w-305)
   }else ctx.fillText(b,w/2,middle)
   tex.needsUpdate=true
  }
  return Object.assign((a,b,colour='#f8f7ef')=>{
   ctx.fillStyle='#f8f7ef';ctx.fillRect(0,0,c.width,c.height)
   ctx.fillStyle=colour;ctx.fillRect(0,c.height/2,c.width,c.height/2)
   ctx.fillStyle='#13191f';ctx.textBaseline='middle';ctx.textAlign='center'
   ctx.font='bold 98px Arial';ctx.fillText(a,396,c.height*.26,740)
   ctx.font='bold 76px Arial';ctx.fillText(b,396,c.height*.76,740);tex.needsUpdate=true
  },{served})
 }
 const label=panel(tote,0,.168,.1425,.098,.044),left=panel(model,-.103,.058,.153,.139,.04774),right=panel(model,.055,.058,.153,.139,.04774)
 const draw=()=>renderer.render(scene,camera)
 function resize(){
  const a=viewer.clientWidth/viewer.clientHeight,h=Math.max(expanded?.72:.49,.58/a)/2
  Object.assign(camera,{left:-h*a,right:h*a,top:h,bottom:-h});camera.updateProjectionMatrix()
  renderer.setSize(viewer.clientWidth,viewer.clientHeight);draw()
 }
 home=()=>{
  const y=expanded?.22:.115
  camera.position.set(.54,y+.79,1.19);controls.target.set(0,y,0);camera.zoom=1;controls.update();resize()
 }
 $('top').onclick=()=>{
  camera.position.set(0,1.5,.001);controls.target.set(0,0,0);camera.zoom=1.15;controls.update();resize()
 }
 $('home').onclick=home;controls.addEventListener('change',draw);new ResizeObserver(resize).observe(viewer)
 $('lift').onclick=()=>{expanded=!expanded;$('lift').textContent=expanded?'Assemble':'Explode view';home();render()}
 /* The server's name for the job and its status. The scale's own words are on the display beside it. */
 function served(r){
  tote.visible=Boolean(r&&!r.waiting&&r.box!=='-');parts.forEach(part=>part.visible=false)
  label.served(r?.box==='?'?'?':r?.box||'','')
  if(!r||r.waiting){left.served(r?'WAITING':'OPENING',r?'FOR APPROVAL':'');right.served(r?r.waiting.slice(0,9):'',r?r.waiting.slice(10):'');return draw()}
  left.served(r.name||(r.box==='?'?'BOX':'BOX STATION'),r.status,r.tone,r.unsure)
  right.served(r.net_g===null||r.net_g<0?'–':(r.net_g/1000).toFixed(3)+' kg',r.scale)
  draw()
 }
 render=()=>{
  if(server.on){tote.position.y=expanded?.211:0;deck.position.y=expanded?.124:0;return served(server.scene())}
  const {id,p,n,status,qty,net,delta}=current
  tote.visible=id!=='-';tote.position.y=expanded?.211:0;deck.position.y=expanded?.124:0
  parts.forEach((part,i)=>part.visible=i<n)
  label(p?'BOX '+id:'?',p?p.part.toUpperCase():'UNPAIRED')
  left(p?'JOB '+p.job:'OPENFACT',(p?'BOX '+id+'  /  ':'')+status,['ACTIVE','TARGET','TARED'].includes(status)?'#f8c534':'#ff6957')
  right(qty===null?'–':qty+' / '+p.target+' PARTS',p?(net/1000).toFixed(3)+' kg'+(delta===null?'':'   '+(delta>0?'+':'')+delta+' g'):'WAITING')
  draw()
 }
 home();render()
}
start().catch(()=>{document.querySelector('main').hidden=true;$('top').hidden=$('home').hidden=$('lift').hidden=true;$('hint').textContent='3D unavailable. The weighing controls still work.'})
