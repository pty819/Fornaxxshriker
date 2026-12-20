from read import *
import csv,json,math
old={r[0]:r[1:] for r in list(csv.reader(open('R4.3-references.csv',encoding='utf-8-sig')))[1:]}
P={}; pads={}; side={}; box={}; value={};desc={}
def place(r,x,y,rot=0,s='F',wh=None,v=None,model=None):
 assert r not in P
 P[r]=(x,y,rot);side[r]=s
 def trans(a,b):
  if s=='B':b=-b
  for i in range((rot%360)//90):a,b=-b,a
  return round(a,5),round(b,5)
 if r in parts:
  d0=fp(r)
  def flat(a):
   if isinstance(a,list):
    for i in a:yield from flat(i)
   elif isinstance(a,(int,float)):yield a
  pts=[trans(i*.0254,-j*.0254) for _,d in d0["POLY"] if d['layerId']==9 for seq in [list(flat(d['path']))] for i,j in zip(seq[::2],seq[1::2])]
  value[r]=v or old[r][1]
  base=[]
  for _,d in d0['PAD']:
   g=d['defaultPad']
   assert d['padAngle']==0
   base.append((d['num'],d['centerX']*.0254,-d['centerY']*.0254,g['width']*.0254,g['height']*.0254,d['hole']['width']*.0254,dict(RECT='rect',OVAL='oval',ELLIPSE='circle')[g['padType']]))
 else: value[r]=v
 if wh:
  pts=[trans(i*wh[0]/2,j*wh[1]/2) for i in [-1,1] for j in [-1,1]]
 if model:
  if len(model)==4:
   a,w,h,shape=model
   base=[(str(i+1),a*j,0,w,h,0,shape) for i,j in enumerate([-1,1])]
  else:base=model
 pads[r]=[]
 for n,i,j,w,h,dr,t in base:
  xx,yy=trans(i,j)
  if rot%180:w,h=h,w
  w,h,dr=[round(z,5) for z in (w,h,dr)]
  pads[r].append((n,xx,yy,w,h,dr,t,nets[parts[r]][n] if r in parts else ''))
  pts.extend([(xx-w/2,yy-h/2),(xx+w/2,yy+h/2)])
 xx,yy=zip(*pts)
 box[r]=tuple(round(z,4) for z in (min(xx),min(yy),max(xx),max(yy)))
def b(r,x,y,rot=0):place(r,x,y,rot,'B')
def cap(r,x,y,rot=0,s='F',v='470nF X7R 100V 1210'):
 place(r,x,y,rot,s,(4.55,2.95),v,(1.45,1.4,2.65,'rect'))
for n,(x,y) in enumerate([(3.5,3.5),(56.5,3.5),(3.5,56.5),(56.5,56.5)]):
 if n==3:place('J10',x,y)
 else:place('H'+str(n+1),x,y,wh=(5.8,5.8),v='M2.5 NPTH',model=[('',0,0,2.7,2.7,2.7,'circle')])
place('J1',54.55,30,-90)
place('J9',5.25,30)
place('PS2',13.1,57.25)
place('Q1',43.35,30,180)
b('F1',47.4,30,180)
b('D2',38.2,29.3,180)
b('R1',37.68,32.05,90)
b('D1',28.72,29.9)
place('C3',35.9,30,90)
place('C51',20.85,52,180)
place('C7',21.9,56.6)
place('C9',30.2,31.3)
b('C8',50.4,57,180)
b('R2',49.5,54.45,180)
for r,y,rot in [('C17',12.05,90),('C1',26.85,90),('C27',41.65,90)]:
 place(r,17.25,y,rot,'F',(13.1,11.1),'470uF 50V D10 H12.5 provisional',(4.2,4.4,2.5,'roundrect'))
for k,y in [(1,16.25),(2,43.75)]:
 x=29.6
 def ref(n):return n[0]+str(k)+n[1:]
 def at(n,u,v,rot=0):place(ref(n),x+u,y+v,rot)
 place('U'+str(k),x,y)
 place('J'+str(k+6),54.55,y+(-.95 if k==1 else .95),-90)
 at('C02',-4.54,-6.96,-90)
 at('C1',-2.76,-6.9,-90)
 at('C00',-.23,-6.28)
 at('C2',2.89,-6.28)
 at('C03',-4.17,6.96,90)
 at('C04',-2.25,6.96,90)
 at('C01',.45,6.28)
 at('C06',3.57,6.28)
 at('C05',-.82,9.425)
 at('C0',-1.55,11.8)
 at('C07',2.3,-8.95)
 at('C8',3.0,8.95)
 at('R5',-3.65,-9.8,180)
 for leg,sign in [(1,-1),(2,1)]:
  at('D'+str(leg),7.63,sign*4.25,sign*90)
  place(ref('L'+str(leg)),44,y+sign*4.8,0,'F',(8.3,8.6),'XAL7050-103 10uH',(2.41,1.92,6.5,'roundrect'))
  cap(ref('C'+str(leg+2)),50.85,y+sign*(6.43 if (k==1)==(leg==2) else 8.26),0)
  b(ref('R'+str(leg+6)),48.1,y+sign*7.55)
  cap(ref('C'+str(leg+4)),54.6,y+sign*7.8,0,'B','100nF C0G 50V 1210')
for r,y in [('U3',19),('U5',29.9),('U4',40.6)]:
 b(r,12.95,y)
for r,x,y in [('C40',10.9,24.25),('C41',15.55,24.25),('C42',10.9,45.85),('C43',15.55,45.85),('C45',15.55,33.65),('C44',10.7,33.65)]:
 b(r,x,y)
for i in range(3):b('R'+str(60+i),20.25,21.55-i*1.95)
for i in range(4):b('R'+str(48+i),20.25,43.25-i*1.95)
for i,n in enumerate([63,64,67,68]):b('R'+str(n),20.25,26.8+2*i)
b('U6',12,49.5);b('U7',18.6,49.5);b('U8',22.43,49.5)
b('C48',26,49.95)
for i,n in enumerate([46,47]):b('C'+str(n),[9,15.5][i],49.6,90)
for i in range(4):b('R'+str(40+i),11.5+3.7*i,52.6)
b('R44',2,22,90);b('R45',2,26,90)
b('R16',22.85,25.7,90);b('R19',22.85,30,90)
for i,x,y in [(1,57.65,32.54),(2,34.9,29.88),(4,18.9,57.8),(5,7.8,52.9),(6,22.84,34.24),(7,25.2,34.2),(8,26.7,3.45)]:b('TP'+str(i),x,y)
for i in range(6):b('C'+str(53+i),[30.65,35.75,40.9,41.35,30.5,36.4][i],[4.5,4.5,3.6,56.6,57.5,57.5][i])
print('missing',set(parts)-set(P))
def bounds(r):
 x,y,_=P[r];a,b,c,d=box[r];return x+a,y+b,x+c,y+d
for r in P:
 a1,b1,c1,d1=bounds(r)
 if min(a1,b1,60-c1,60-d1)<.1:print('edge',r,bounds(r))
 for q in P:
  if q<=r or (side[r]!=side[q] and not (r.startswith('H') or q.startswith('H') or 'J10' in (q,r))):continue
  a2,b2,c2,d2=bounds(q)
  gap=max(a1-c2,b1-d2,a2-c1,b2-d1)
  if gap<.12:print('gap',r,q,round(gap,3),bounds(r),bounds(q))
nn=sorted(set(n for r in pads for *_,n in pads[r] if n))
def net(n):return f'(net {nn.index(n)+1} "{n}")' if n else ''
out=['''(kicad_pcb (version 20221018) (generator pcbnew)
(general (thickness 1.6)) (paper "A4")
(layers (0 "F.Cu" signal)(1 "In1.Cu" power)(2 "In2.Cu" power)(3 "In3.Cu" power)(4 "In4.Cu" power)(31 "B.Cu" signal)
(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user)(46 "B.CrtYd" user "b.courtyard")(47 "F.CrtYd" user "f.courtyard")(48 "B.Fab" user)(49 "F.Fab" user))
(setup (pad_to_mask_clearance 0))
(net 0 "")
(gr_rect (start 0 0)(end 60 60)(layer "Edge.Cuts")(width 0.05)(fill none))''']+[net(n) for n in nn]
def ft(k,txt,x,y,s,size,hide=False):
 return f'(fp_text {k} "{txt}" (at {x} {y}) (layer "{s}.Fab") {"hide" if hide else ""} (effects(font(size {size} {size})(thickness 0.10)) {"(justify mirror)" if s=="B" else ""}))'
for r,(x,y,rot) in P.items():
 s=side[r];a1,b1,c1,d1=box[r]
 out.append(f'(footprint "R50_{r}" (layer "{s}.Cu")(at {x} {y})')
 if r in old and old[r][0]=="空焊":out.append("(attr smd dnp)")
 out.append(ft('reference',r,0,0,s,0.5 if c1-a1<4 else .75))
 out.append(ft('value',value[r],0,1,s,.5,True))
 for l in ['CrtYd','Fab']:
  out.append(f'(fp_rect (start {a1} {b1})(end {c1} {d1})(layer "{s}.{l}")(width 0.05)(fill none))')
 for n,i,j,w,h,dr,t,nt in pads[r]:
  typ='np_thru_hole' if r.startswith('H') else ('thru_hole' if dr else 'smd')
  ly='"*.Cu" "*.Mask"' if dr else f'"{s}.Cu" "{s}.Mask"'+('' if r.startswith('TP') else f' "{s}.Paste"')
  out.append(f'(pad "{n}" {typ} {t} (at {i} {j})(size {w} {h}) '+(f'(drill {dr})' if dr else '')+f'(layers {ly}) '+ ('(roundrect_rratio 0.1)' if t=='roundrect' else '')+net(nt)+')')
 out.append(')')
def save():
 open('R50-A1.kicad_pcb','w').write('\n'.join(out+[')']))

def tr(n,w,*pts,layer='F'):
 for (x,y),(u,v) in zip(pts,pts[1:]):
  if (x,y)!=(u,v):out.append(f'(segment(start {x:.4f} {y:.4f})(end {u:.4f} {v:.4f})(width {float(w)})(layer "{layer}.Cu")(net {nn.index(n)+1}))')
def via(n,x,y,sz=.65,dr=.3):
 out.append(f'(via(at {x:.4f} {y:.4f})(size {sz})(drill {dr})(layers "F.Cu" "B.Cu")(net {nn.index(n)+1}))')
for ch,y in [('L_',16.25),('R_',43.75)]:
 for sg,pn in [(-1,'P'),(1,'N')]:
  sw=ch+'SW_'+pn
  def line(n,w,*xy,layer='F'):tr(n,w,*[(i,y+sg*j) for i,j in xy],layer=layer)
  line(sw,.4,(34.2,1.625),(34.2,3.575))
  for j in (1.625,2.275,2.925,3.575):line(sw,.4,(33.9 if j<2 else 33.04,j),(35.3,j))
  line(sw,1.58,(35.3,2.59),(36.64,2.59),(37.23,2),(39.05,2),(41.59,4.54))
  line(sw,.35,(29.925,2.765),(29.925,4.6),(29.925,5.15),(30.32 if sg==-1 else 31,6.28))
  line(ch+'BST'+pn,.33,(29.275,4.6),(29.275,5.28),(28.42 if sg==-1 else 29.1,6.28))
  line('PVDD_24V',.38,(30.575,4.6),(33.175,4.6))
  c=31.74 if sg==-1 else 32.42
  line('PVDD_24V',.65,(c,4.6),(c,6.28),(c,7.2),(30.45 if sg==-1 else 31.15,8.95))
  for xx in [c-.4,c+.4]:via('PVDD_24V',xx,y+sg*7.22,.60,.30)
  line('PVDD_24V',.45,(c-.4,7.22),(c+.4,7.22))
  for xg,vx in [(c+1.5,c+1.5),(37.23,37.23)]:
   for off in [0,.85] if vx<36 else [-.48,.48]:
    a,b=(6.28,7.25) if vx<36 else (6.5,8.18)
    line('GND',.45,(xg+off*0.35,a),(vx+off,b)); via('GND',vx+off,y+sg*b,.60,.30)
  sp=ch+'SPK_'+pn
  vcap=6.43 if (ch=='L_')==(pn=='N') else 8.26
  line(sp,1.1,(46.41,4.8),(47.45,4.8),(49.4,6.75),(49.4,vcap))
  line('GND',.68,(52.3,vcap),(51.7,10.08))
  via('GND',51.7,y+sg*10.08)
  line(sp,1,(46.41,4.8),(49.25,4.8))
  for xv in [48.25,49.2]:via(sp,xv,y+sg*4.8,.75,.35)
  line(sp,.98,(45.2,7.55),(45.5,7.55),(48.25,4.8),(49.25,4.8),layer='B')
  line(ch+('RC1' if sg<0 else 'RC2'),.68,(51,7.55),(53.15,7.8),layer='B')
  line('GND',.68,(56.05,7.8),(57.95,7.8),layer='B')
  via('GND',57.95,y+sg*7.8)
  line(sp,1.35,(49.25,4.8),(49.25,2.76),(54.55,-2.54+sg*(-.95 if ch=='L_' else .95)),layer='B' if sg<0 else 'F')
 for suffix,i,j,u,v in [('DIG',25,-3.575,25.06,-6.01),('AVDD',26.025,4.6,25.43,6.01),('GVDD',27.325,4.6,27.35,6.01)]:
  tr(ch+'VREG_'+suffix,.34,(i,y+j),(u,y+v))
 tr('AMP_3V3',.32,(27.325,y-4.6),(26.84,y-6.15))
 for i,j,u,v in [(25.43,7.91,24.35,7.91),(27.35,7.91,28.46,7.91),(25.06,-7.91,23.87,-7.91),(26.84,-7.65,27.99,-7.65)]:
  tr('GND',.38,(i,y+j),(u,y+v));via('GND',u,y+v,.60,.30)
 tr('GND',.38,(31.4,y),(34.2,y))
 tr('GND',.38,(34.2,y-.975),(34.2,y+.975))

def viacheck():
 import re
 for line in out:
  if line.startswith('(via'):
   x,y,sz,dr=map(float,re.findall(r'\d+\.\d+',line)[:4])
   for r in pads:
    for num,i,j,w,h,*_ in pads[r]:
     dx=abs(P[r][0]+i-x)-w/2;dy=abs(P[r][1]+j-y)-h/2
     if max(dx,dy)<dr/2+.03:print('via in pad?',r,num,x,y,round(max(dx,dy)-dr/2,2))
for nm,ly,l,t1,r1,b1 in [('GND','In1',.4,.4,59.6,59.6),('PVDD_24V','In2',6.8,.6,41.3,59.4),('AMP_3V3','In3',8.35,7.3,34.9,59.4),('GND','In4',.4,.4,59.6,59.6)]:
 out.append(f'(zone(net {nn.index(nm)+1})(net_name "{nm}")(layer "{ly}.Cu")(hatch edge 0.5)(connect_pads yes(clearance 0.25))(min_thickness 0.2)(fill yes(thermal_gap 0.3)(thermal_bridge_width 0.3))(polygon(pts(xy {l} {t1})(xy {r1} {t1})(xy {r1} {b1})(xy {l} {b1}))))')
def pad(r,n):
 return next((P[r][0]+i,P[r][1]+j,nt) for num,i,j,*_,nt in pads[r] if str(n)==num)
def fan(r,n,x,y,w=.48):
 i,j,nt=pad(r,n);via(nt,x,y,.6,.3);tr(nt,w,(i,j),(x,y),layer=side[r])
for r in ['C17','C1','C27']:
 for ix in [1,2]:
  x,y,n=pad(r,ix)
  for dx in [-3.8]:
   for dy in [-1.35,0,1.35]:
 
    via(n,x+dx,y+dy,.65,.3)
    tr(n,.64,(x,y+dy),(x+dx,y+dy))
  for dy in [-3.0,3.0]:
   if (ix==2 and dy>0) or (ix==1 and dy<0):continue
   for dx in [.01,.81]:
    via(n,x+dx,y+dy,.65,.3)
    tr(n,.6,(x+dx,y),(x+dx,y+dy))
for ch,y in [('1',16.25),('2',43.75)]:
 def c(n):return 'C'+ch+n
 fan('U'+ch,17,28.83,y+3.66,.33)
 tr('PVDD_24V',.63,(28.03,y+9.425),(26.6,y+10.855),(26.6,y+11.8))
 tr('GND',.63,(29.53,y+9.425),(29.5,y+11.8))
 fan(c('0'),1,27.62,y+11.65)
 fan(c('0'),2,28.55,y+11.65)
 fan(c('1'),1,26.38,y-5.49,.33)
 for suf in ['07','8']:
  x0,y0,n=pad(c(suf),2)
  fan(c(suf),2,x0-1.23,y0)
 for yoff in [-.57,.57]:
  via('GND',35.1,y+yoff)
  tr('GND',.4,(34.2,y+yoff),(35.1,y+yoff))
 # Exposed-pad bridges, vias adjacent to the six windows
 for yy in [-1.46,0,1.46]:
  tr('GND',.48,(26.743,y+yy),(28.343,y+yy))
 for i in [26.743,27.56,28.343]:
  for j in [-2.63,2.63]:
   via('GND',i,y+j)
   tr('GND',.42,(i,y+j),(i,y+j*.55))
 tr('GND',.5,(27.56,y-2.63),(27.56,y+2.63))
 tr('GND',.5,(26.743,y-1.46),(26.743,y+1.46))
 tr('GND',.5,(28.343,y-1.46),(28.343,y+1.46))
tr('VIN_24V',1.5,(54.55,32.54),(52.94,32.54),(50.4,30),layer='B')
tr('VIN_24V',.65,(57.65,32.54),(54.55,32.54),layer='B')
tr('VIN_FUSED',1.5,(44.4,30),(41.65,30),layer='B')
tr('VIN_FUSED',1,(41.65,28.65),(41.65,31.35),layer='B')
for j in [28.65,29.55,30.45,31.35]:
 via('VIN_FUSED',41.65,j,.72,.35)
 tr('VIN_FUSED',.85,(41.65,j),(43.6,j))
for x in [39.1,39.9,40.7]:fan('Q1',3,x,33.62,.65)
for r in ['C7','C9']:
 for i,dx in [(1,1.02),(2,-1.02)]:
  x,y,n=pad(r,i)
  fan(r,i,x+dx,y) if r=='C7' else fan(r,i,x,y+1.85)

for y in [16.25,43.75]:
 for i,dy in [(26.675,4.6),(27.975,4.6),(26.025,-4.6),(27.975,-4.6)]:
  tr('GND',.34,(i,y+dy),(i,y+dy*.8),(26.743 if i<27 else 27.56,y+dy*.57))
 tr('GND',.34,(25,y+3.575),(25.65,y+3.575),(26.743,y+2.63))
fan('Q1',1,38.27,27.72)
tr('REV_GATE',.4,(38.27,27.72),(36.875,28.835),(36.875,29.3),(37.68,31.1),layer='B')
tr('PVDD_24V',.6,(39.525,29.3),(39.525,33.62),layer='B')
fan('R1',2,37.56,34.05)
fan('D1',1,24.65,32.28)
fan('D1',2,33.5,32.46)
fan('C3',1,34.17,28.48)
fan('C3',2,34.0,31.45)
fan('C51',1,21.35,51.04)
fan('C51',2,20.2,50.82)
fan('TP8',1,25.38,3.45)
tr('PVDD_24V',.5,(34.9,29.88),(34.17,28.48),layer='B')
for r in ['C53','C54','C55','C56','C57','C58']:
 for i,dx in [(1,1.03),(2,-1.03)]:
  x,y,n=pad(r,i)
  fan(r,i,x+dx,y)




for x,y,txt in [(56.1,8.25,'SPK L'), (56.45,22.65,'GND'), (56.45,37.35,'+24V'),(56.1,51.72,'SPK R')]:
 out.append(f'(gr_text "{txt}" (at {x} {y})(layer "F.SilkS")(effects(font(size .83 .83)(thickness .12))))')
viacheck()
if __name__=="__main__":save()
