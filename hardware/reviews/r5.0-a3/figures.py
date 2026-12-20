"""Generate A2/A3 upper-edge and impedance comparison."""
from verify import overlay, A2, A3, footprints, point_side, delta, root
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import FuncFormatter
import pandas as pd
from pathlib import Path
font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if font.exists(): plt.rcParams['font.family']=FontProperties(fname=str(font)).get_name()
plt.rcParams.update({'axes.spines.right':False,'axes.spines.top':False,'text.color':'#142f44',
                     'axes.labelcolor':'#335268','axes.edgecolor':'#a9bac5','xtick.color':'#405e74','ytick.color':'#405e74'})
fig=plt.figure(figsize=(14.8,9),facecolor='#f5f8fb')
fig.text(.04,.941,'ACM8816     /     A2 → A3     顶边缩减 4 mm',fontsize=21,weight='bold')
fig.text(.04,.897,'两面均从正面投影，按原板底边对齐。深色为重排器件，虚线为新板边。',fontsize=12)
for i,(s,dy) in enumerate([(A2,0),(A3,4)]):
    rects=overlay(s); fps=footprints(s)
    for side in ['F','B']:
        x=.04+.485*(side=='B');y=.656-.249*i
        ax=fig.add_axes([x,y,.44,.179])
        ax.set_aspect('equal');ax.set_xlim(-.2,60.2);ax.set_ylim(14.5,-.5)
        ax.axis('off')
        ax.set_title(['A2    60 × 60 mm','A3    60 × 56 mm'][i]+('    /    正面' if side=='F' else '    /    背面'),loc='left',fontsize=12,pad=3)
        ax.add_patch(Rectangle((0,dy),60,60,fc='white',ec='#8297a8',lw=1))
        for r,(l,t,u,d) in rects.items():
            if point_side(fps[r])!=side and r not in ['H1','H2']:continue
            if t+dy>14.5:continue
            dark=r in delta
            color=('#126b83' if side=='F' else '#485489') if dark else '#d9e6ef'
            ax.add_patch(Rectangle((l,t+dy),u-l,d-t,fc=color,ec='white',lw=.75))
            if r.startswith('H'):
                ax.add_patch(Circle(((l+u)/2,(t+d)/2+dy),1.35,color='white'))
            if ((d+t)/2+dy<=14 or r=='J7') and (u-l>2 or dark):
                ax.text((l+u)/2,min(13,(d+t)/2+dy),r,color='white' if dark and not r.startswith('H') else '#193949',
                        fontsize=7.8 if u-l>3.2 else 6.6,ha='center',va='center')
        if i==0:ax.axhspan(0,4,color='#f07748',alpha=.18)
        ax.axhline(4,color='#c04a22',lw=1.35,ls='--')
z=pd.read_csv(root/'Z.csv')
ax=fig.add_axes([.076,.09,.55,.229])
for n,c,label in [('A2','#b34c2d','A2'),('R50-A3','#0b718e','A3')]:
    a=z[[n+'_L_mohm',n+'_R_mohm']].max(axis=1)
    ax.loglog(z.Hz,a,label=label,lw=2,color=c)
ax.set_xlim(1e4,1e7);ax.set_ylim(2,300);ax.set_yticks([3,10,30,100,200],['3','10','30','100','200'])
ax.set_xticks([1e4,1e5,4.8e5,1e6,5e6,1e7],['10 k','100 k','480 k','1 M','5 M','10 M'])
ax.grid(alpha=.28);ax.legend(loc='upper left',frameon=False,ncols=2)
ax.set_title('双通道同相激励    /    取两端较大值',loc='left',pad=10)
ax.set_ylabel('|Z|  (mΩ)');ax.set_xlabel('频率  (Hz)')
fig.text(.68,.309,'标称模型     A2 → A3',size=14,weight='bold')
for k,(label,value) in enumerate([('左路板内压降','4.08 → 3.72 mV'),('480 kHz','19.37 → 19.53 mΩ'),('5 MHz','42.05 → 36.80 mΩ'),('100 kHz–10 MHz 峰值','174.1 → 158.1 mΩ')]):
    fig.text(.68,.255-k*.05,label,size=11);fig.text(.95,.255-k*.05,value,size=11,ha='right',color='#0b627a')
fig.text(.68,.042,'每路 1 A。计算值仅供比较，待核实叠层和元件参数。',fontsize=10,color='#4a6273')
fig.savefig(root/'review.png',dpi=150)
