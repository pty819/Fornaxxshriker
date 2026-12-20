from run import *
import matplotlib.pyplot as plt,base64,io
from plane import a,idx
df=pd.read_csv('scan.csv');assert len(df)==3591
nom=df[df.id==0].set_index('case');d=df[df.id>0]
m=d.pivot(index='id',columns='case',values='drop_mV')
src=pd.read_csv('source_test.csv')
names7=['3×680 µF','2×1000 µF','2×470 µF','2×220 µF polymer','MLCC only','MLCC + RC','3×470 µF']
colors=['#193759','#659acc','#008673','#bd8730','#c83f29','#8253a0','#e73882']
def picture(fig):
 b=io.BytesIO();fig.tight_layout();fig.savefig(b,format='png',dpi=152);plt.close(fig)
 return '<img src="data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()+'">'
def table(data):
 return '<div>'+data.to_html(float_format=lambda x:f'{x:.2f}',border=0)+'</div>'
def graph(mode):
 fig,ax=plt.subplots(figsize=(9,3.95))
 for k,n,c in zip('ABCDEFG',names7,colors):
  ac=pd.read_csv(k+'_AC.csv');tt=pd.read_csv(k+'_time.csv')
  if mode==0: ax.loglog(ac.Hz,ac.R_mOhm,color=c,label=k+' '+n)
  if mode==1: ax.semilogx(tt.us,tt.R_drop_mV,color=c,label=k+' '+n)
  if mode==2: ax.loglog(ac.Hz,ac.transfer_mOhm,color=c,label=k+' '+n)
 ax.set_xlabel('Time (us)' if mode==1 else 'Frequency (Hz)');ax.set_ylabel(['Right port (mOhm)','Right PVDD droop (mV)','L to R transfer (mOhm)'][mode])
 if mode!=1:ax.axvline(480000,color='grey',linestyle=':');ax.set_xlim(10,1e8)
 else:ax.set_xlim(.1,10000)
 ax.grid(alpha=.22);ax.legend(fontsize=8,ncol=3,loc='lower center',bbox_to_anchor=(.5,1))
 return picture(fig)
fig,ax=plt.subplots(figsize=(6,5));ax.imshow(a==idx,cmap='Blues',extent=[0,98,98,0],interpolation='nearest')
for key,pts in zip(['Q1','C1','C17','C27','PS2','L+','L-','R+','R-','AV1','AV2'],ports):
 x,y=np.mean(pts,axis=0);ax.scatter(*np.array(pts).T,s=8,color='orange');ax.text(x+1,y,key,fontsize=8,color='darkred',bbox=dict(facecolor='white',alpha=.95,edgecolor='none',pad=1))
ax.set(xlabel='mm',ylabel='mm from top')
geom=picture(fig)
result=nom[['Vpp_100','IMdrive_mVrms','drop_mV','return_mV','Z480R','Zx_10000']].copy()
result.columns=['100Hz mVpp','双音 mVrms','阶跃 mV','回馈 mV','480k mΩ','跨声道10k mΩ']
qs=m.div(m.A,axis=0).quantile([.05,.5,.95]).T
qs.columns=['相对A P05','中位','P95']
qs['归一到1A P95 mV']=d.assign(x=d.drop_mV/d.loadA).groupby('case').x.quantile(.95)
for key in ['Z480R','Zx_10000','Vpp_100']:
 z=d.pivot(index='id',columns='case',values=key);qs[key+' / A']=z.div(z.A,axis=0).median()
stress=src[(src.Rpath==45)].pivot(index='case',columns='tau_us',values='maxV')
params=pd.DataFrame(ranges,index=['低','标称','高']).T
html=f'''<!doctype html><html lang="zh"><meta charset="UTF-8"><meta name="viewport" content="width=device-width"><title>R4.3 | 24 V PDN</title><style>body{{margin:3em auto;max-width:920px;padding:0 15px;font:16px/1.7 system-ui;color:#18354b}}h2{{border-top:2px solid #078775;padding-top:15px;margin-top:36px}}b,h1{{color:#006956}}div{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;white-space:nowrap}}th,td{{text-align:right;padding:6px 10px;border-bottom:1px solid #cce1e3;font-size:14px}}thead{{background:#eff6f6}}img{{width:100%;max-width:900px}}small{{color:#536776}}</style>
<small>FORNAXXSHRIKER  /  R4.3 EVT  /  双 ACM8816  /  24 V  /  2026-12-20</small>
<h1>储能电容减到多少，代价在哪里？</h1>
<p><b>首板保留 A。缩体积先试 G，保留供电裕量优先 B。</b> 在这组模型里，A、B 的阶跃压降接近。C 的阶跃变化不大，但 10 kHz 跨声道供电耦合接近翻倍。全陶瓷 E 在 480 kHz 表现好，几 kHz 到几十 kHz 却出现较大阻抗。F 的阻尼支路只缓解部分工况。声学变化需要实测。</p>
<p>A 在 C1、C17、C27 各装 680 µF。B、C、D 空出 C1，在 C17/C27 分别采用 1000、470、220 µF，D 假设聚合物铝。E 去掉三颗电解。F 在 E 基础上于 C1 节点并联一支串联 RC，标称 0.10 Ω 与四颗并联 10 µF MLCC，24 V 下合计有效 20 µF。G 在原三个位置各用一颗 470 µF，参数与 C 相同。各组均保留原七颗 10 µF。更换封装只模拟电气接入点，不表示原板装得下。</p>
<h2>01　负载与频率响应</h2>
{table(result)}
<p>100 Hz 是双声道同相 50 Hz、每声道 7 W、效率 90% 的功率纹波。双音是每声道合计 7 W、1 和 1.1 kHz 等幅，按 100、2000、2100、2200 Hz 四个功率分量合成。均为右侧母线电压，不是喇叭输出失真。阶跃为总计 1 A，两侧均分，指数时间常数 1 µs，取两侧最大压降。回馈为总计 1 A、400 µs 的反向电流脉冲，假设电源可双向吸收，只能作小信号近似。</p>
{graph(1)}
<p>慢速分量主要由源阻抗决定。标称总电流振幅 0.648 A，公共路径直流电阻 85 mΩ 单独就贡献约 110 mVpp。若模块控制更慢、输出阻抗有峰值，结果会移动。低频电容无法替代减小线路和保护器件的电阻。</p>
{graph(0)}
<p>虚线为 480 kHz。自阻抗以在本声道注入 1 A、另一侧不驱动时的端口电压计算。由于电解支路的 ESL，增加容量可能移动反谐振，单频排名不能代表整个频带。10 MHz 以上只作趋势筛查。</p>
{graph(2)}
<p>若左侧在 10 kHz 有 0.1 A 的电流分量，A、B、C、E 的右侧供电扰动约为 1.22、1.41、2.45、14.98 mV。转移阻抗并非音频串扰指标。局部自阻抗在某些频率的相消也会使转移阻抗幅值高于自阻抗。</p>
<h2>02　不确定性与上电边界</h2>
<p>512 组对数拉丁超立方抽样，同一行参数依次跑七个电路。前三列是每次相对 A 的阶跃峰值比，后三列是对应量相对 A 的比值中位数。分位数描述所设扫描空间，不表示实际产品失效率。</p>
{table(qs)}
<p>下表是低阻长线应力测试。路径 45 mΩ、900 nH、Rreg=0，理想源由 0 升至 24 V，列为指数时间常数 µs，单元为峰值 V。模型无启动限流、MOS 栅极动态、负载启动及非线性钳位。仅用于比较振铃风险，不能预测 HLK 冷启动、判定保险丝或作为上电操作建议。</p>
{table(stress)}
<p>在低阻长线情形，纯 MLCC 热接入可超过板载 36 V 输入等级 Buck 的正常工作范围。是否超绝对额定值需以所购模块为准。串联 RC 的 100 mΩ 是试验值，未做浪涌额定值选型。按理想 2.5 A 恒流单独给 A 标称电容充电，CΔV/I 约 20 ms，E 约 0.34 ms。电源额定输出不等于启动限流点。</p>
<h2>03　同一模型的补充工况</h2>
{table(nom[['Vpp_40','Vpp_200','burst_drop_mV','burst_rebound_mV','loss_mW','maxcap_mW','loadratio']])}
<p>40/200 Hz 为播放 20/100 Hz 的母线 mVpp。burst 为 50 Hz 三周，按从零起始的正弦平方驱动，列为压降和回弹。loss 为 100 Hz 负载纹波叠加总计 1 A RMS 同相 480 kHz 人工应力下所有并联支路 ESR 损耗 mW，F 包含阻尼电阻。maxcap 为最大单支路，非温升认证。loadratio 用右侧 20 kHz 以下最大自阻抗除以 40 W 理想恒功率负载的 14.4 Ω，仅为量级检查。没有 HLK、Buck、功放实测复阻抗，无法验证实际闭环相位裕度或稳定性。</p>
<h2>04　从 PCB 到模型</h2>
<p>源自 <a href="https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r4.3-98">GitHub R4.3</a> 的 Gerber、PTH 钻孔、BOM、逐位坐标及输出仿真说明。图为 G2 主覆铜近似掩模与注入位置，L/R 的 ± 仅标两组取电点，不是输出端。</p>
{geom}
<p>plane.py 将 G2 区域按 0.05 mm 光栅化，弧段用弦近似。仅保留主连通区域，未精细复刻热焊盘、边界线和钻孔。按 0.25 mm 网格做单位方阻网络消元，在 Q1 后六过孔参考下对十组端口求阻抗矩阵。0.5 mm 对照见 sheet10.csv。地层近似连续，电源与回流合计 2 mΩ/方，回路电感按同一几何矩阵乘以 Lsq 估计。端口与贴片连接以集总量补偿，非三维场提取。C107/18、C207/28 分别合并到两片各两组 PVDD 过孔，C10/20 归入 AVCC，C3 归 PS2 输入。每声道两组 PVDD 各分担一半电流。C12/106/105 及右侧对应小电容近似为每支 90 nF，数字域去耦不并入母线。</p>
<p>电源戴维南模型 Z=Rpath+sLfeed+Rreg·s/(s+2πfc)，包含线材、F1、Q1 和稳压响应的合并假设。未按实际海凌科频响拟合。各电容用串联 RLC。A/B/C/D 每颗基准 ESR 为 30/25/45/20 mΩ，ESL 为 12/14/11/6 nH。对同类元件同步改变参数，未模拟个体失配。基准 ESR 为建模假设，不能从目录 100 kHz 阻抗直接推断。使用 NumPy 状态空间特征分解，逐工况在 10 Hz、480 kHz、100 MHz 用独立频域矩阵解交叉核对并检查互易性及极点。</p>
{table(params)}
<p>单位为 R 系 mΩ、L 系 nH（Lsq 每方）、fc kHz、C10eff µF、bulk 系列为乘数、loadA 为总阶跃 A，rise 与 hot 为 µs。F 的 Rdam 单位 mΩ。逐点数据见配套 ZIP。</p>
<h2>05　实板最有价值的验证</h2>
<p>先保留原装 A，在同一电源、线长和假负载下测 J1 与两片 PVDD 就地差分电压。记录正常冷启动、静音到双声道 50 Hz、双音和单声道 5 kHz 驱动时另一侧的 10 kHz 电源分量。先拟合电源与线束，再对比 G 和 C。用实际电解阻抗及 MLCC 偏压数据更新模型。勿直接用理想源热插拔作为验证方法。</p>'''
Path('R43-PDN.html').write_text(html)
