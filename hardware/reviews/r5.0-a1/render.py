import re
from draft import *
import matplotlib.pyplot as pl
from matplotlib.patches import Rectangle,Circle,FancyBboxPatch
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
bold=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
power='#bc4f2b';bulk='#aa5410';ic='#15549a';ind='#087266';logic='#67549d';io='#334658';ml='#14788a';light='#f1f5f8';navy='#122e44'
fig=pl.figure(figsize=(15.6,9.15),facecolor='#f6f9fb')
def label(x,y,st,sz=11,c=navy,strong=False,**kw):fig.text(x,y,st,color=c,fontsize=sz,fontproperties=bold if strong else font,**kw)
label(.036,.932,'ACM8816   /   R5.0 A1     双声道功放布局',22,strong=True)
label(.965,.935,'60 × 60 mm     /     6 层     /     设计评审稿',13,io,True,ha='right')
label(.036,.887,'正面   ·   右边三组端子从上到下依次接左喇叭、24 V、右喇叭',12,ic,True)
label(.525,.887,'背面投影   ·   与正面坐标对齐，虚线框标出芯片背面',12,logic,True)
def col(r):
 if r=='J1':return power
 if r in ['C17','C1','C27']:return bulk
 if r in ['U1','U2']:return ic
 if r[0]=='L':return ind
 if r in ['C13','C14','C23','C24','C15','C16','C25','C26','R17','R18','R27','R28']:return ml
 if r[0]=='J' or r.startswith('TP'):return io
 if r in ['F1','Q1','PS2','R1','D2','C3','C7','C51'] or r[0]=='D':return power
 return logic if side[r]=='B' else '#486887'
for s,left in zip('FB',[.033,.523]):
 ax=fig.add_axes([left,.121,.435,.742]);ax.set_aspect('equal')
 ax.set(xlim=(0,60),ylim=(60,0),xticks=range(0,61,10),yticks=range(0,61,10))
 ax.tick_params(labelsize=8,colors='#5f7989',length=0,pad=5);ax.xaxis.tick_top()
 for spine in ax.spines.values():spine.set_color('#92a6b2')
 for i in range(5,60,5):
  ax.axvline(i,color='#e4edf3',lw=.6,zorder=0);ax.axhline(i,color='#e4edf3',lw=.6,zorder=0)
 for l in out:
  if l.startswith('(segment') and '"'+s+'.Cu"' in l:
   xx,yy,xx2,yy2,ww=map(float,re.findall('-?\\d+\\.\\d+',l))
   ax.plot([xx,xx2],[yy,yy2],color='#c0d6d6',lw=ww*7.85,solid_capstyle='round',zorder=1)
  elif l.startswith('(via'):
   xx,yy=map(float,re.findall('-?\\d+\\.\\d+',l)[:2])
   ax.add_patch(Circle((xx,yy),.18,fc='#92aaaf',ec='none',zorder=2))
 for r,(x,y,rot) in P.items():
  a1,b1,c1,d1=bounds(r);w=c1-a1;h=d1-b1;cx=(a1+c1)/2;cy=(b1+d1)/2
  if r.startswith('H') or r=='J10':
   ax.add_patch(Circle((x,y),2.78,fc='#d0dce4',ec='#89a1b0'))
   ax.add_patch(Circle((x,y),1.35 if r!='J10' else 1.6,fc='white',ec='#63798c'))
   if r=='J10':ax.text(x,y,'J10',ha='center',va='center',size=6.5,color=io)
   continue
  if s!=side[r]:
   if r in ['U1','U2']:
    ax.add_patch(Rectangle((a1,b1),w,h,lw=1.15,edgecolor=ic,facecolor='none',ls='--'))
    ax.text(x,y,r+'   EP',color=ic,fontsize=10,ha='center',va='center',weight='bold')
   if s=='B':
    for n,i,j,ww,hh,dr,t,net1 in pads[r]:
     if dr:ax.add_patch(Circle((x+i,y+j),ww/2,fc='#dde7ed',ec='#899fad',linewidth=.6))
   continue
  color=col(r);dnp=old[r][0]=='空焊'
  ax.add_patch(FancyBboxPatch((a1+.025,b1+.025),w-.05,h-.05,boxstyle='round,pad=0,rounding_size=0.19',fc='white' if dnp else color,ec=color,ls='--' if dnp else '-',lw=.7,zorder=3))
  name={'J9':'J9     /     IDC 20','PS2':'PS2\n3.3 V','J7':'J7\nL−   /   L+','J8':'J8\nR−   /   R+','J1':'J1\nGND  /  +24 V','U1':'U1\nACM8816','U2':'U2\nACM8816','U3':'U3\n8T245','U4':'U4\n8T245','U5':'U5\nTMUX1511','Q1':'Q1\nP-MOS'}.get(r,r)
  if r in ['C1','C17','C27']:
   ax.add_patch(Circle((x,y),5,fc='none',ec='#efd3af',lw=1,zorder=4))
   name=r+'\n470 µF'
   ax.text(x,y-5.77,'+',color='white',size=9,zorder=5,ha='center',va='center')
  if r.startswith('L'):name=r+'\n10 µH'
  sz=min(10,max(4.4, min(w,h)*2.9),max(4.4,max(w,h)*10.8/max(len(i) for i in name.splitlines())))
  if r in ['J7','J8','J1','U5']:sz=7.25
  if r.startswith('TP'):sz=4.5
  ax.text(cx,cy,name,ha='center',va='center',rotation=90 if h>w*1.35 else 0,fontsize=sz,color=color if dnp else 'white',weight='bold',zorder=5)
label(.036,.072,'三颗电解的正极朝上。右侧 J1 上孔为 GND，下孔为 +24 V。',11,io)
label(.525,.072,'右侧为四组 10 Ω + 100 nF 阻尼。虚线元件默认空焊。',11,io)
label(.036,.03,'图中为器件包络及部分走线。未完成布线，不能投板。',10,power,True)
label(.965,.03,'R5.0   /   A1       •       位置单位 mm       •       非装配图',10,io,ha='right')
fig.savefig('R50-A1-layout.png',dpi=190)
with open('R50-BOM.csv','w',encoding='utf-8-sig',newline='') as f:
 z=csv.writer(f);z.writerow('位号 评审状态 暂定规格或原料号 原4.3料号 面 原点Xmm 原点Ymm 包络宽mm 包络深mm 旋转CW度_相对旧封装镜像后 备注'.split())
 for r,(x,y,rot) in sorted(P.items()):
  a1,b1,c1,d1=bounds(r)
  change=r not in old or value[r]!=old[r][1]
  z.writerow([r,'机械' if r.startswith('H') else '候选贴片' if change else old[r][0],value[r],old[r][1] if r in old else '',side[r],x,y,round(c1-a1,3),round(d1-b1,3),rot,'贴片封装复核' if change else '仅评审'])
with open('R50-pads.csv','w',encoding='utf-8-sig',newline='') as f:
 z=csv.writer(f);z.writerow(['ref','pad','net','side','Xmm','Ymm','Wmm','Hmm','drill_mm'])
 for r,(x,y,rot) in sorted(P.items()):
  for n,i,j,ww,hh,dr,t,nt in pads[r]:
   z.writerow([r,n,nt,side[r],round(x+i,5),round(y+j,5),ww,hh,dr])
print(collections.Counter(side.values()))
