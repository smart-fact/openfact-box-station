"""OpenFACT concept assemblies. All source coordinates in mm."""
import cadquery as cq, json, math, sys, os
from pathlib import Path

from math import sin,cos,pi
base=Path(__file__).resolve().parents[1]
os.chdir(base)
for d in ['work','renders','models']:Path(d).mkdir(exist_ok=True)
palette=dict(ink='17202A',case='303C48',steel='B5C1CA',dark='0D141A',red='E43736',amber='FFB900',orange='FF671F',white='F8F8F3',paper='F9F8EE',blue='0096CD',gray='81909B',light='DCE1E5',green='279674',black='090E12',gold='C9944E',pcb='17695F',tote='576977',rubber='212631')
def start(name,span,eye,look):
 global ass,items,project
 project=name
 ass=cq.Assembly(name=name)
 items=dict(span=span,eye=eye,look=look,palette=palette,objects=[])
def item(kind,mat,**kw):
 items['objects'].append(dict(kind=kind,mat=mat,**kw))
def save():
 ass.save('models/'+project+'.step')
 Path('work/'+project+'.json').write_text(json.dumps(items))
 print(project,len(items['objects']),flush=True)
def solid(n,s,m,proxy=False):
 k=n+'_'+str(len(ass.objects))
 color=bytes.fromhex(palette[m])
 assert s.val().isValid(),k
 ass.add(s,name=k,color=cq.Color(*[c/255 for c in color]))
 if not proxy:
  file='work/'+project+k+'.stl'
  s.val().exportStl(file,tolerance=.025,angularTolerance=.12)
  item('mesh',m,file=file,name=k)
def brick(w,d,h,r):
 a=cq.Workplane('XY').box(w,d,h)
 if r:a=a.edges('|Z').fillet(r)
 return a
def b(n,x,y,z,w,d,h,r,m,rot=0,proxy=False):
 a=brick(w,d,h,r)
 if rot:a=a.rotate((0,0,0),(1,0,0),rot)
 solid(n,a.translate((x,y,z)),m,proxy)
def c(n,x,y,z,r,h,m):
 solid(n,cq.Workplane('XY').circle(r).extrude(h).translate((x,y,z-h/2)),m)
def txt(s,x,y,z,size,m='white',rot=0,align='CENTER',bold=True):
 item('text',m,s=s,p=[x,y,z],size=size,rot=rot,align=align,bold=bold)
def wire(coords,r,m,curved=True):
 item('wire',m,points=coords,r=r,curved=curved)
def bolt(x,y,z,s=1):
 c('Screw',x,y,z,.96*s,.24*s,'steel')
 c('Socket',x,y,z+.13*s,.44*s,.05*s,'dark')
def screen(x,y,z,w,h,rows):
 def plate(n,u,v,a,h0,m,q=0):
  b(n,x+u,y-q,z+v,a,h0,.65,min(1,a/4,h0/4),m,90)
 plate('Glass',0,0,w+9,h+9,'dark')
 plate('EPD',0,0,w,h,'paper',.6)
 for i,(s,m) in enumerate(rows):
  rh=h/len(rows);v=h/2-rh*(i+.5)
  if m:plate('Status',0,v,w-1,rh-.5,m,1)
  txt(s,x-w*.45,y-1.5,z+v,min(rh*.78,w*.084),'black',90,'LEFT')
def port(x,y,z,w,h):
 b('Metal',x,y,z,w,h,1,min(h*.35,1.8),'steel',90)
 b('Recess',x,y-.7,z,w-1.5,h-1.5,1,min((h-1.5)*.35,1.2),'black',90)
 b('Tongue',x,y-1.28,z,w*.59,1,.25,.24,'gray',90)
def station(exploded=True):
 if exploded:start('exploded',975,(.82,-1.58,.91),(0,0,209))
 else:start('station',738,(.82,-1.58,1.13),(0,0,100))
 for x in [-168,168]:
  for y in [-118,118]:c('Foot',x,y,4,14,8,'rubber')
 b('Plinth',0,0,14,399,299,12,16,'ink')
 b('Trim',0,0,21,398,298,2,15,'orange')
 s=brick(400,300,72,16).cut(brick(389,289,73,12).translate((0,0,6)))
 solid('Base',s.translate((0,0,58)),'case')
 first=len(items['objects'])
 screen(-103,-151,58,139,47.74,[('JOB 14286',None),('BOX 007   /   ACTIVE','amber')])
 screen(55,-151,58,139,47.74,[('12 / 24    PARTS',None),('0.960 kg    +80 g',None)])
 for obj in items['objects'][first:]:
  if obj['kind']=='text' or obj.get('name','').startswith('Status'):obj['display']=True
 txt('OpenFACT',160,-150.7,68,8,'white',90)
 port(148,-150.6,47,15,7.6);port(171,-150.6,47,10,4.8)
 b('Fixed_plate',0,0,33,322,212,10,8,'steel')
 b('Spacer',-49,0,50,32,29,24,3,'ink')
 s=brick(130,29,25,1)
 for u in [-10,10]:s=s.cut(cq.Workplane('XZ').center(u,0).circle(10.5).extrude(50,both=True))
 for u in [-57,-42,42,57]:s=s.cut(cq.Workplane().center(u,0).circle(2.6).extrude(30,both=True))
 solid('Load_cell',s.translate((0,0,74.5)),'steel')
 for u in [-57,-42]:bolt(u,87*0,87.2,3.3)
 b('Deck_spacer',49,0,94,34,30,14,2,'ink')
 b('Weight_module',-115,-46,42,24,32,8,2,'white')
 b('Reader',120,53,42,24,48,8,2,'white')
 b('Controller',65,-65,43,12,24,10,1,'blue')
 for i,m in enumerate(['black','red','white','green']):
  wire([(-118+i*2,-30,42),(-120+i*2,-5,45),(-96+i*2,16+i*2,48),(-70,22+i*2,65),(-50,14,70+i*2)],.93,m)
 for x in [-147,147]:
  for y in [-93,93]:bolt(x,y,38.2,4)
 # Deliberate vertical separation for the exploded view
 dz=230 if exploded else 106
 b('Weighing_deck',0,0,dz,386,286,10,12,'steel')
 b('Pad',0,0,dz+6,379,279,2,10,'rubber')
 for x in [-161,161]:
  for y in [-111,111]:b('Grip',x,y,dz+8,44,24,2,4,'case')
 z=326 if exploded else 115
 first=len(items['objects'])
 s=brick(382,282,118,10).cut(brick(371,271,120,6).translate((0,0,5)))
 for x in [-190,190]:s=s.cut(brick(22,101,26,7).translate((x,0,28)))
 solid('Tote',s.translate((0,0,z+59)),'tote')
 for v,w,d,h in [(5,390,290,9),(99,397,297,5),(115,400,300,10)]:
  solid('Rim',brick(w,d,h,12).cut(brick(379,279,h+2,9)).translate((0,0,z+v)),'tote')
 for x in [-174,-158,158,174]:
  for y in [-142,142]:b('Rib',x,y,z+54,4,9,94,1,'tote')
 b('Tote_label',0,-141.5,z+53,102,47,1,3,'paper',90)
 txt('BOX  007',0,-142.2,z+63,13,'black',90)
 txt('PIVOT BRACKETS',0,-142.2,z+44,6.7,'black',90)
 for obj in items['objects'][first:]:obj['group']='Label' if obj['kind']=='text' else 'Box'
 for i in range(6):
  for j in range(2):
   x=-150+i*60;y=-96+j*64
   a=brick(48,48,3,4)
   for dx in [-14,14]:a=a.cut(cq.Workplane().center(dx,-10).circle(4).extrude(10,both=True))
   arm=cq.Workplane('XZ').box(48,52,3).edges('|Y').fillet(6).cut(cq.Workplane('XZ').center(0,10).circle(7).extrude(20,both=True))
   solid('Bracket',a.union(arm.translate((0,22,25))).translate((x,y,z+6)),'steel')
 save()
if __name__=='__main__':
 station();station(False)
