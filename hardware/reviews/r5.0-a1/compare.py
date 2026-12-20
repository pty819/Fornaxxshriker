from balance import *
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
from matplotlib.font_manager import FontProperties
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
bold=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
dark='#102d46';orange='#b74619';teal='#00726c';gray='#50687f'
fig=plt.figure(figsize=(14,8.58),facecolor='#f7f9fa')
def txt(x,y,t,sz,c=dark,weight=0,**kw):
 fig.text(x,y,t,fontproperties=bold if weight else font,fontsize=sz,color=c,**kw)
txt(.046,.935,'R5.0    /    把 24 V 入口移到两个声道之间',22,dark,1)
txt(.95,.937,'ACM8816    •    60 × 60 mm    •    正面同尺度',12,gray,1,ha='right')
A=json.load(open('A0-geometry.json'))['boxes']
for k,B in enumerate([A,get_data()]):
 left=.046+.501*k
 p=list(calc(B))
 txt(left,.865,['A0    原布局','A1    中间进电'][k],15,[gray,teal][k],1)
 txt(left+.408,.865,f'左 {p[0]:.1f}%     右 {p[1]:.1f}%',13,gray,1,ha='right')
 ax=fig.add_axes([left,.18,.408,.666]);ax.set_xlim(0,60);ax.set_ylim(60,0);ax.set_aspect('equal')
 ax.set_xticks([]);ax.set_yticks([])
 for sp in ax.spines.values():sp.set_color('#aac2cd')
 ax.axvspan(0,30,color='#eef4f7');ax.axvline(30,ls='--',color='#9db8c3',lw=.9)
 for r,(s,x,y,u,v) in B.items():
  if s!='F':continue
  w,h=u-x,v-y;X=x+w/2;Y=y+h/2
  if r.startswith('H') or r=='J10':
   ax.add_patch(Circle((X,Y),2.8,fc='#dae5e9',ec='#a4b7c1',lw=.6))
   ax.add_patch(Circle((X,Y),1.35,fc='white',ec='#a4b7c1',lw=.6));continue
  can=r in ('C1','C17','C27')
  c=orange if r in ['J1','Q1','C3'] else teal if can else dark if r in ['U1','U2'] else '#4a6781' if r[0] in 'LJ' or r=='PS2' else '#9bafbd'
  ax.add_patch(FancyBboxPatch((x+.025,y+.025),w-.05,h-.05,boxstyle='round,pad=0,rounding_size=.2',fc=c,ec='none'))
  if can:ax.add_patch(Circle((X,Y),4.94,fc='none',ec='#81c4bd',lw=1))
  t={'J9':'J9   /   IDC20','J7':'J7\nL OUT','J8':'J8\nR OUT','J1':'J1\n24 V','Q1':'Q1','PS2':'PS2\n3.3 V','U1':'U1\n8816','U2':'U2\n8816'}.get(r,r)
  if min(w,h)<3.6:continue
  ax.text(X,Y,t,fontsize=11 if not r.startswith('D') else 8,ha='center',va='center',weight='bold',color='white',rotation=90 if r=='J9' or r.startswith('D') else 0)
 g=chan(B)
 txt(left,.127,f'J9 与电解间隙   {g[0]:.2f} mm',12,teal,1)
 txt(left+.408,.127,f'电解与功放芯片间隙   {g[1]:.2f} mm',11,dark,1,ha='right')
txt(.046,.065,'橙色为输入和保护，绿色为三颗电解。占用率按每半块板的正面封装矩形包络计算，包含安装孔。',11,gray)
txt(.046,.028,'图中省略走线与小件位号。A1 仍有 135 处未连接，仅供评审。',10,orange,1)
fig.savefig('R50-A0-A1.png',dpi=182)
