from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#b5c6d5','axes.axisbelow':True,'axes.unicode_minus':False})
a,b,ink='#8397ad','#007569','#122d45'
z=pd.read_csv('Z.csv')
data=pd.read_csv('routing.csv').set_index('case')
v=pd.read_csv('loops.csv')
fig,axes=plt.subplots(2,2,figsize=(14,8.6))
fig.subplots_adjust(left=.088,right=.968,bottom=.14,top=.81,wspace=.29,hspace=.54)
fig.text(.045,.919,'ACM8816    /    R5.2     供电与回流路径',fontsize=23,color=ink)
fig.text(.046,.865,'60 × 56 mm    ·    6 层    ·    24 V    /    计算值，未测实板    /    灰色为 R5.1，绿色为 R5.2',color=ink,fontsize=13)
p,q,r,t=axes.ravel()
for ax,txt in zip(axes.ravel(),['双声道同相取流的等效阻抗   (mΩ)','相对 R5.1 的阻抗变化   (%)','控制线与 I²S 的近邻平行段互容总和   (fF)','六处换层的最近地孔距离   (mm)']):
    ax.set_title(txt,loc='left',pad=12,color=ink)
    ax.grid(axis='y',color='#e3e9f0')
    ax.tick_params(length=0,pad=5,colors=ink)
def Z(k):return z[[k+'_L',k+'_R']].max(axis=1)
for k,col,style in [('R51',a,'-'),('R52',b,'--')]:
    p.loglog(z.Hz/1e6,Z(k),style,color=col,lw=2.5,label=k.replace('R5','R5.'))
q.semilogx(z.Hz/1e6,(Z('R52')/Z('R51')-1)*100,color=b,lw=2)
q.axhline(0,color=a,lw=.9)
for ax in [p,q]:
    ax.set_xlim(.1,10); ax.set_xticks([.1,.384,1,2,5,10],['0.1','0.384','1','2','5','10 MHz'])
    ax.minorticks_off()
p.legend(frameon=False,loc='upper center',ncol=2)
p.set_yticks([5,10,20,50,100,200],['5','10','20','50','100','200'])
for k,col,offset in [('R51',a,-.18),('R52',b,.18)]:
    rs=r.bar(np.arange(3)+offset,data.loc[k,['C80_fF','C140_fF','C200_fF']],width=.34,color=col)
    r.bar_label(rs,fmt='%.1f',padding=3,fontsize=10)
    ts=t.bar(np.arange(6)+offset,v.loc[v.case==k,'spacing_mm'],width=.34,color=col)
    t.bar_label(ts,fmt='%.2f',padding=3,fontsize=9)
r.set_ylim(0,160);t.set_ylim(0,2.7)
r.set_xticks(range(3),['80 µm','140 µm','200 µm']);r.set_xlabel('假设外层到参考地的距离')
t.set_xticks(range(6),['BCLK 1','BCLK 2','LRCK 1','LRCK 2','SDIN 1','SDIN 2'])
t.set_xlabel('同名孔按 X 坐标递增排列')
fig.text(.046,.033,'模型范围    /    电阻网格与集总 RLC、二维静电截面和局部回流环路。图中互容仅统计同层边距小于 0.5 mm 的平行段。',color=ink)
fig.savefig('PI-EM.png',dpi=140)
