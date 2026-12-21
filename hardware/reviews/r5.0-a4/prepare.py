"""Rebuild the A4 snapshot. Work on a copy if you have edited it."""
import csv, hashlib, math, re, subprocess, uuid
from pathlib import Path
from collections import defaultdict

root=Path(__file__).resolve().parent
old=root.parent/'r5.0-a3'
board=root/'R50-A4.kicad_pcb'
A3=(old/'R50-A3.kicad_pcb').read_text()
assert hashlib.sha256(A3.encode()).hexdigest()=='96530f11860b93e6f8610b46dfcc3efb5875909b46c253905e1f47c0136c14ed'
def records(s,kind,level=1):
    return re.findall(r'^\t{%d}\('%level+kind+r'(?=\s).*?^\t{%d}\)$'%level,s,re.S|re.M)
def xy(b,key='at'):
    return tuple(float(x) for x in re.search(r'\('+key+r' ([-.\d]+) ([-.\d]+)',b).groups())
def ref(b):
    return re.search(r'\(property "Reference" "([^"]+)"',b)[1]
def num(p):
    return p.split('"')[1]
def uid(key):
    return uuid.uuid5(uuid.NAMESPACE_URL,'ACM8816-R50-A4-'+key)
def table(path):
    with open(path,encoding='utf-8-sig') as f:return list(csv.reader(f))
def save(name,rows):
    with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
bom=table(old/'R50-A3-BOM.csv')[1:]
parts={r[0]:r for r in bom}
dnp={r[0] for r in bom if r[1]=='空焊'}
land={ref(b):b for b in records(A3,'footprint')}
def update(b):
    r=ref(b)
    windows=[]
    def add(x,y,w,h):
        windows.append(f'\t\t(pad "" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Paste") (uuid "{uid(r+str(len(windows)))}"))')
    def no_paste(s):
        return s.replace(' "F.Paste"','').replace(' "B.Paste"','')
    for p in records(b,'pad',2):
        n=num(p)
        x,y=xy(p)
        q=p
        if r in dnp:q=no_paste(p)
        if r in ('U1','U2'):
            if n=='0':
                # Match QFN48_FC pad 0 in the manufacturer's ASCII PCB.
                if (x,y)==(-2.8574,-1.46):
                    q=no_paste(p).replace('(at -2.8574 -1.46)','(at -2.0574 0)').replace('(size 1.2 1.08)','(size 2.8 4)')
                else:q=''
            elif max(abs(x),abs(y))<4:
                assert n in ('19','30','42')
                q=no_paste(p)
            else:
                q=p.replace('(layers "F.Cu"','(solder_paste_margin -0.02)\n\t\t\t(layers "F.Cu"')
        if r=='Q1' and n=='2':
            q=no_paste(p)
            for i in [-1,1]:
                for j in [-1,1]:add(round(x+i*1.37,5),round(y+j*1.34,5),2.46,2.40)
        if r.startswith('L') and r[1:].isdigit():
            q=no_paste(p)
            for i in [-1,0,1]:add(x,round(y+i*2.12,5),1.8,1.87)
        if r in ('C1','C17','C27'):
            q=no_paste(p)
            for i in [-1,1]:add(x,round(y+i*1.1,5),2.27,1.89)
        if q!=p:b=b.replace(p,q,1)
    if r in ('U1','U2'):
        for x in [-2.7574,-1.3574]:
            for y in [-1.32,0,1.32]:add(x,y,1.10,1.08)
        # Short separated apertures prevent stacked paste where arms intersect.
        for s in [-1,1]:
            add(.325,2.765*s,.33,1.40)
            add(3.55,2.895*s,.33,1.60)
            for x in (1.2575,2.6175):add(x,2.115*s,1.145,.33)
        add(3.55,0,.32,2.68)
        for x in (.96,2.49):add(x,0,1.30,.32)
    if windows:b=b[:-2]+'\n'.join(windows)+'\n\t)'
    if '(attr ' not in b:
        kind=parts[r][1]
        typ={'机械':'exclude_from_pos_files exclude_from_bom','测试点':'exclude_from_pos_files exclude_from_bom','机壳连接':'through_hole exclude_from_pos_files exclude_from_bom','插件':'through_hole'}.get(kind,'smd')
        b=b[:-2]+f'\t\t(attr {typ})\n\t)'
    return b
def generate():
    s=A3.replace('(5 "F.SilkS" user','(13 "F.Paste" user)\n\t\t(15 "B.Paste" user)\n\t\t(1 "F.Mask" user)\n\t\t(3 "B.Mask" user)\n\t\t(5 "F.SilkS" user',1)
    s=re.sub(r'^\t\(footprint .*?^\t\)$',lambda m:update(m[0]),s,flags=re.M|re.S)
    from markings import silk
    s=re.sub(r'^\t\(gr_text .*?^\t\)$','',s,flags=re.M|re.S)
    s=s.rstrip()[:-1]+'\n'+silk(land,parts,dnp,xy,records,uid)+'\n)\n'
    board.write_text(s)
    subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--all-track-errors','--exit-code-violations','--save-board','-o','DRC.txt',board.name],cwd=root,check=True)
if __name__=='__main__':generate()
