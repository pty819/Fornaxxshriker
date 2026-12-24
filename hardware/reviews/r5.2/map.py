import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Rectangle,FancyBboxPatch
from matplotlib.font_manager import FontProperties
from collections import defaultdict
import csv
fig=plt.figure(figsize=(18,11.75),facecolor='#f3f6fa')
ink='#102c47'
bold=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
reg=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def caption(x,y,t,size,fg=ink,face=bold,ha='left'):
 fig.text(x,y,t,fontsize=size,color=fg,fontproperties=face,ha=ha)
caption(.032,.946,'ACM8816    /    R5.2      双面手焊位号图',24)
caption(.968,.949,'60 × 56 mm     ·     六层板     ·     工程样板',15,ha='right')
caption(.032,.90,'正面向上    /    48 个贴片，5 个插件',15)
caption(.524,.90,'沿竖轴左右翻板    /    背面向上，41 个贴片',15)
P=defaultdict(list)
for r in list(csv.reader(open('R52-pads.csv',encoding='utf-8-sig')))[1:]:
 P[r[0]].append([r[1],*map(float,r[4:9])])
from prepare import bom as data
for z in data:
 if z[0] in {'U5': (12.95, 26.099999999999998, 0), 'C44': (10.7, 29.849999999999998, 0), 'C45': (15.55, 29.849999999999998, 0), 'TP7': (19.25, 22.85, 0), 'R63': (9.85, 22.05, 0), 'R64': (13.45, 22.05, 180), 'R42': (2, 26.25, 90)}:
  x,y,k={'U5': (12.95, 26.099999999999998, 0), 'C44': (10.7, 29.849999999999998, 0), 'C45': (15.55, 29.849999999999998, 0), 'TP7': (19.25, 22.85, 0), 'R63': (9.85, 22.05, 0), 'R64': (13.45, 22.05, 180), 'R42': (2, 26.25, 90)}[z[0]];z[5:7]=[x,y]
  if k%180:z[7],z[8]=z[8],z[7]
navy='#214866'; teal='#007c73'; red='#b64421'; orange='#ffd75c'; slate='#627786'
for i,side in enumerate('FB'):
 ax=fig.add_axes([.029+i*.492,.22,.45,.656])
 ax.set_aspect('equal');ax.set_xlim(-.3,60.3);ax.set_ylim(56.3,-.3);ax.axis('off')
 ax.add_patch(Rectangle((0,0),60,56,fc='white',ec=ink,lw=1.3))
 def xp(x):return x if i==0 else 60-x
 def box(x,y,w,h,c,ec='none',ls='-',lw=.8,rad=.18):
  ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle=f'round,pad=0,rounding_size={rad}',fc=c,ec=ec,linestyle=ls,lw=lw))
 def tag(x,y,t,c='white',size=9,angle=0):
  ax.text(x,y,t,ha='center',va='center',color=c,fontsize=size,rotation=angle,fontweight='bold')
 for row in data:
  k,stat,_,_,s=row[:5]
  x,y,w,h=map(float,row[5:9]);x=xp(x)
  if k[0]=='H' or k=='J10':
   ax.add_patch(Circle((x,y),2.57,fc='#e5edf2',ec='#9baeb9'))
   ax.add_patch(Circle((x,y),P[k][0][-1]/2,fc='white',ec=slate))
   tag(x,y,k,ink,8)
   continue
  if s!=side:
   if stat=='插件':
    for no,a,j,_,_,d in P[k]:
     ax.add_patch(Circle((xp(a),j),d*.74,fc='#e8eef2',ec=slate,lw=.7))
     if no=='1':tag(xp(a),j,'1',navy,6.6)
   continue
  if k.startswith('TP'):
   ax.add_patch(Circle((x,y),.77,fc='#ffdc8f',ec='#c0902a',lw=.65))
   tag(x,y,k[2:],ink,7.8)
   continue
  if k=='PS2':y-=2.65
  if stat=='空焊':
   box(x,y,w-.10,h-.10,'#ffede6',red,'--',.86)
   tag(x,y,k,red,8 if h<2 else 9.2)
   continue
  if stat=='插件':
   box(x,y,w,h,'#e6edf5',navy)
   if k in ('J1','J7','J8'):
    tag(x+1.8,y,k,ink,12)
    for no,a,j,*_ in P[k]:
     tag(x-1.95,j,('24V' if no=='1' else 'GND') if k=='J1' else ('L' if k=='J7' else 'R')+('+' if no=='1' else '–'),navy,10)
   elif k=='J9':
    for no,a,j,*_ in P[k]:
     ax.add_patch(Rectangle((a-.6,j-.6),1.2,1.2,color=navy if no!='1' else '#e88e11'))
    tag(x,11.45,'J9',ink,11)
   else:tag(x,y,k,ink,12)
   continue
  if k in ['C1','C17','C27']:
   box(x,y,w,h,'#d8f1ed',teal)
   ax.add_patch(Circle((x,y),5,fc='white',ec=teal))
   tag(x,y,k,teal,14);tag(x,y-4.04,'+',red,14);tag(x,y+4.1,'−',ink,14)
   continue
  isIC=k.startswith('U')
  a,b=w-.09,h-.09
  box(x,y,a,b,navy if isIC or k[0] in 'QF' else teal)
  ang=90 if h>w*1.4 and w<=2.2 else 0
  av,height=(h,w) if ang else (w,h)
  size=min(13,av*7.4/len(k),height*5.55)
  if k.startswith('L'):
   tag(x,y-.9,k,'white',size,ang)
   tag(x,y+1.0,'100',orange,10)
  else:tag(x,y,k,'white',size,ang)
  if isIC or k[0] in 'DQ':
   _,u,v,*_=next(z for z in P[k] if z[0]=='1')
   u=xp(u);rad=.27 if min(w,h)<4 else .39
   u=min(x+w/2-rad-.12,max(u,x-w/2+rad+.12));v=min(y+h/2-rad-.12,max(v,y-h/2+rad+.12))
   ax.add_patch(Circle((u,v),rad,fc=orange,ec=ink,lw=.35,zorder=8))
caption(.032,.18,'手焊版钢网印 45 件。背面烙铁焊，三颗铝电解后装，最后装插件。',13.5)
caption(.524,.18,'橙色虚线框默认不装    /    黄色圆点标出 IC、Q、D 的 1 脚',13.5)
caption(.032,.134,'电解电容的正极朝上。三个端子自上而下为左声道、24 V 输入、右声道。',12.2,slate,reg)
caption(.524,.134,'空焊位包括 C8、C53–C58、D1、R2、R63、R64、R67、R68。',12.2,slate,reg)
caption(.032,.067,'从背面看，J9 焊点在右侧，金色圆圈内数字为 TP 测试点。图中方向按焊盘编号绘制，焊前请核对实物极性和封装。',12.2,ink,reg)
caption(.968,.067,'EPC0650-100M-TK   /   10 μH',12.2,red,bold,'right')
fig.savefig('R52-assembly.png',dpi=200)
