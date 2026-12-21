"""Scale proof drawn from the actual PCB and stencil archives, in mm."""
from artwork import *
from zipfile import ZipFile
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle,Rectangle
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
shell=fn("GEOSGetExteriorRing",P,P)
seq=fn("GEOSGeom_getCoordSeq",P,P)
size=fn("GEOSCoordSeq_getSize",I,P,c.POINTER(I))
getxy=fn("GEOSCoordSeq_getXY",I,P,I,c.POINTER(D),c.POINTER(D))
simplify=fn('GEOSTopologyPreserveSimplify',P,P,D)
def outline(g):
    g=simplify(g,.001)
    s=seq(shell(g))
    n=I();x=D();y=D()
    assert s and size(s,c.byref(n))
    pts=[]
    for i in range(n.value):
        assert getxy(s,i,c.byref(x),c.byref(y))
        pts.append((x.value,y.value))
    return pts
def draw(ax,shapes,color):
    polys=[outline(a.g) for a in shapes]
    assert polys
    ax.add_collection(PolyCollection(polys,facecolors=color,edgecolors='none'))
def layer(file,ext):
    with ZipFile('R50-A4-'+file+'.zip') as z:
        return z.read(next(f for f in z.namelist() if f.endswith(ext))).decode()
def pcb(ext):return gerber(layer('PCB','.'+ext))
fig=plt.figure(figsize=(210/25.4,297/25.4))
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
bold=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
ink='#142f46';color='#007f75';steel='#4e6376';gold='#dbac58';gray='#cad8e1'
def text(x,y,s,sz=9,c=ink,b=False,ha='left'):
    fig.text(x/210,1-y/297,s,ha=ha,va='center',fontsize=sz,color=c,fontproperties=bold if b else font)
def line(x,y,u,v,c=gray,lw=.6):
    fig.add_artist(Line2D([x/210,u/210],[1-y/297,1-v/297],lw=lw,color=c,solid_capstyle='butt'))
text(15,15,'ACM8816   /   R5.0 A4     装配校样',17,ink,True)
text(195,15,'60 × 56 mm    /    6 层',10,color,True,'right')
text(15,26,'A4 纸按实际大小打印，关闭适应页面。先量底部 50 mm 标尺，再比对端子、铝电解底座和孔距。',9,steel)
line(15,32,195,32)
hits=sum((drills(layer('PCB','-'+k+'.drl')) for k in ['PTH','NPTH']),[])
for i,side in enumerate('tb'):
    x=25+100*i
    ax=fig.add_axes([x/210,(297-47-56)/297,60/210,56/297])
    ax.set_xlim((60,0) if i else (0,60));ax.set_ylim(56,0);ax.axis('off')
    ax.add_patch(Rectangle((0,0),60,56,fc='#114841',ec='none'))
    draw(ax,pcb('g'+side+'s'),gold)
    draw(ax,pcb('g'+side+'o'),'white')
    for a,h,d in hits:ax.add_patch(Circle((a,h),d/2,fc='white' if d>.5 else '#082c2d',ec='none',zorder=3))
    text(x,40,('背面    /    左右翻转后观察' if i else '正面    /    J9 在左侧'),10,ink,True)
    text(x+60,40,'1 : 1',9,color,True,'right')
text(15,112,'金色为阻焊开窗，白色为丝印及较大钻孔。小暗点标示过孔钻位，图上不显示阻焊之下的走线。',9,steel)
line(15,120,195,120)
text(15,130,'U1   /   ACM8816QFR     阻焊与手焊钢网叠图',13,ink,True)
text(195,130,'10 : 1',10,color,True,'right')
ax=fig.add_axes([15/210,(297-141-106)/297,106/210,106/297])
ax.set_xlim(24.3,34.9);ax.set_ylim(17.55,6.95);ax.axis('off')
m=[a for a in pcb('gts') if a.ref=='U1']
p=[a for a in gerber(layer('Hand-Stencil','.gtp')) if a.ref=='U1']
assert len(m)==57 and len(p)==65
draw(ax,m,gray);draw(ax,p,color)
ax.add_patch(Circle((24.43,8.675),.093,fc='#ce502a',ec='none'))
for j,(s,fg) in enumerate([('阻焊开窗',gray),('锡膏开口',color),('1 脚定位示意','#ce502a')]):
    y=148+8*j
    line(132,y,137,y,fg,7)
    text(141,y,s,9)
text(132,180,'0 脚    /    GND',10,ink,True)
text(132,188,'整块焊盘 2.80 × 4.00 mm',9,steel)
text(132,195,'六窗各 1.10 × 1.08 mm',9,steel)
text(132,202,'锡膏面积比 63.64%',9,steel)
text(132,217,'内部异形焊盘',10,ink,True)
text(132,225,'19、30、42 脚各开 4、3、4 窗',9,steel)
text(132,232,'锡膏面积比约 68.6% 至 68.7%',9,steel)
text(132,239,'两颗芯片布局方向相同。',9,steel)
line(15,254,195,254)
text(15,263,'正面钢网跳过 C1、C17、C27，三颗电解后装。背面空焊位和测试点均无锡膏开口。',9)
line(15,277,65,277,ink,1)
for i in range(11):line(15+5*i,277,15+5*i,277-(3 if i%2==0 else 1.6),ink,.8)
text(70,276,'50 mm',9,ink,True)
text(195,276,'仅用于打印校样。制板、开网分别使用对应 ZIP。',8.5,steel,False,'right')
fig.savefig('R50-A4-proof.pdf',metadata={'CreationDate':None})
