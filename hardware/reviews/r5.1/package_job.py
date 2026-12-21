"""Package only checked files. Do not place stencil data in the PCB upload."""
from prepare import *
from artwork import gerber
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from collections import Counter
import json

prod=root/'prod'
def load(k):
    found,=prod.glob('*.'+k)
    return found
def archive(name,files):
    p=root/('R51-'+name+'.zip')
    with ZipFile(p,'w') as z:
        for filename,blob in sorted(files.items()):
            info=ZipInfo(filename)
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,blob)
    with ZipFile(p) as z:
        assert z.testzip() is None and set(z.namelist())==set(files)
        for fn,data in files.items():assert z.read(fn)==data
    print(name, len(files), 'files. Archive readback OK')
def packages():
    frames=[load('gm1')]
    copper=[load(k) for k in 'gtl g1 g2 g3 g4 gbl gts gbs gto gbo'.split()]
    drills=[prod/f'R51-{s}.drl' for s in ('PTH','NPTH')]
    archive('PCB',{f.name:f.read_bytes() for f in frames+copper+drills})
    top=load('gtp');back=load('gbp')
    archive('SMT-Stencils',{f.name:f.read_bytes() for f in frames+[top,back]})
    src=top.read_text()
    # Remove just flashes under these component attributes. Keep D-code selections.
    later={'C1','C17','C27'}
    hand=[];skip=False
    for l in src.splitlines():
        if l.startswith('%TO.C,'):skip=l[6:-2] in later
        if l.startswith('%TD'):skip=False
        if not skip or l.startswith('D'):hand.append(l)
    data='\n'.join(hand)+'\n'
    a,b=gerber(src),gerber(data)
    assert len(a)==232 and len(b)==220
    assert [s[:-1] for s in a if s.ref not in later]==[s[:-1] for s in b]
    assert len({s.ref for s in b})==45
    archive('Hand-Stencil',{frames[0].name:frames[0].read_bytes(),'R51-Hand-F_Paste.gtp':data.encode()})
    print('Hand stencil: 45 devices, 220 apertures. C1/C17/C27 excluded. B.Paste excluded.')
def values(r):
    k=parts[r][2]
    choices={'100nF C0G 50V 1210':'C1210C104J5GACAUTO','470nF X7R 100V 1210':'C1210C474K1RACTU'}
    desc={'0603B104K101NT':'100 nF 100 V 0603','0805B105K250NT':'1 uF 25 V 0805',
          '0805B106K160NT':'10 uF 16 V 0805','0805B475K250NT':'4.7 uF 25 V X7R 0805',
          '1210B106K500NT':'10 uF 50 V 1210','1210B226K250NT':'22 uF 25 V 1210',
          '0805W8F4701T5E':'4.7 kOhm 0805','0805W8F1002T5E':'10 kOhm 0805',
          '0805W8F1502T5E':'15 kOhm 0805','0805W8F220JT5E':'22 Ohm 0805',
          'SR2512FK-7W10RL':'10 Ohm 2512 pulse','ACM8816QFR':'QFN48_FC',
          'S6125-M2-5.0A':'5 A 2410','SUD50P06-15':'P-MOS TO-252','SS58B':'SMB',
          'BZT52C12':'12 V SOD123','K7803M-1000R3':'3.3 V 1 A SIP3'}
    if r in ('C1','C17','C27'):return '','470 uF 50 V SMD D10 H12.5, P8.4','厂商及底座待确认，手焊后装'
    if r in ('U6','U7'):return 'CN809S','CONSONANCE 如韵 SOT-23 / C246435','1 GND / 2 RESET_N / 3 VCC，须核对厂牌脚序'
    if r in coils:
        return mpn,'RORE 汇磁 10 µH ±20% 7.1×6.6×5.0 mm (H max) 35/40 mΩ typ/max Idc 5.5 A Isat 12 A','指定型号，丝印 100'
    if k in choices:return choices[k],k,'参考选型'
    return k,desc.get(k,k),'按设计料号'
def tables():
    cur=board.read_text()
    data={ref(b):b for b in records(cur,'footprint')}
    grouped=defaultdict(list)
    padrows=[['Ref','Pad','Net','Layer','Xmm','Ymm','Wmm','Hmm','Drill_mm','Shape']]
    refs=[['位号','状态','面','型号或规格','原点X','原点Y','包络中心X','包络中心Y','1脚X','1脚Y','1脚网络','安装备注']]
    smd=[['Reference','Side','Courtyard_X_mm','Courtyard_Y_mm','Pin1_X_mm','Pin1_Y_mm','Pin1_net','Part_or_spec']]
    for r in sorted(parts):
        f=data[r];x,y=xy(f);rc=f.split('(fp_rect')[1]
        l,t=xy(rc,'start');u,v=xy(rc,'end')
        cx=round(x+(l+u)/2,5);cy=round(y+(t+v)/2,5)
        side=parts[r][4];stat=parts[r][1]
        first=['','','']
        for p in records(f,'pad',2):
            if not any(k in p for k in ('F.Cu','B.Cu','*.Cu')):continue
            a,j=xy(p);px=round(x+a,5);py=round(y+j,5)
            n=re.search(r'\(net "([^"]+)"',p)
            name=n[1] if n else ''
            if num(p)=='1':first=[px,py,name]
            d=re.search(r'\(drill ([.\d]+)\)',p)
            padrows.append([r,num(p),name,'TH' if d else side,px,py,*xy(p,'size'),d[1] if d else 0,p.split('"')[2].split()[1]])
        part,desc,note=values(r)
        if stat in ('贴片','候选贴片','插件'):
            typ='THT' if stat=='插件' else 'SMD'
            grouped[typ,part,desc,note].append(r)
            if typ=='SMD':smd.append([r,side,cx,cy,*first,part or desc])
        else:note=stat
        refs.append([r,stat,side,part or desc,x,y,cx,cy,*first,note])
    groups=[['位号','数量','安装方式','设计料号或参考型号','规格','状态']]
    for (typ,p,d,n),rs in grouped.items():groups.append([' '.join(rs),len(rs),typ,p,d,n])
    assert sum(g[1] for g in groups[1:])==94 and len(smd)==90 and len(refs)==119
    for file,rows in [('BOM',groups),('parts',refs),('SMD-anchors',smd),('pads',padrows)]:
        save('R51-'+file+'.csv',rows)
    oldrows=table(prev/'R50-A5-BOM.csv')
    newrows=table(root/'R51-BOM.csv')
    assert [a for a in oldrows if a[0]!='U6 U7']==[a for a in newrows if a[0]!='U6 U7']
    assert [a[:4] for a in newrows if a[0].startswith('L')]==[[' '.join(coils),'4','SMD',mpn]]
    print('Only U6 and U7 sourcing clarified versus A5. No new parts.')
    print('48 front + 41 back SMD and 5 through-hole parts. 13 DNP, 7 test, 3 NPTH and J10 excluded from order BOM.')
if __name__=='__main__':
    packages()
    tables()
