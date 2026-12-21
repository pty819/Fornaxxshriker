"""Rebuild the A5 snapshot. Work on a copy if you have edited it."""
import csv, hashlib, math, re, subprocess, uuid
from pathlib import Path
from collections import defaultdict

root=Path(__file__).resolve().parent
old=root.parent/'r5.0-a3'
board=root/'R50-A5.kicad_pcb'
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
    return uuid.uuid5(uuid.NAMESPACE_URL,'ACM8816-R50-A5-'+key)
def table(path):
    with open(path,encoding='utf-8-sig') as f:return list(csv.reader(f))
def save(name,rows):
    with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
bom=table(old/'R50-A3-BOM.csv')[1:]
parts={r[0]:r for r in bom}
dnp={r[0] for r in bom if r[1]=='空焊'}

prev=root.parent/'r5.0-a4'
A4=(prev/'R50-A4.kicad_pcb').read_text()
assert hashlib.sha256(A4.encode()).hexdigest()=='1cd1169a0a8ec83c511cc16db894f4083dd70b12ee0a2a5eab359d9e3c95abb6'
coils=('L11','L12','L21','L22')
mpn='EPC0650-100M-TK'
for r in coils:
    parts[r][1:4]=['贴片',mpn,mpn]
    parts[r][7:9]=['7.1','6.6']

def update(f):
    if ref(f) not in coils:return f
    assert 'XAL7050-103 10uH' in f
    f=f.replace('XAL7050-103 10uH',mpn+' 10uH').replace('(property "Description" ""','(property "Description" "RORE 10uH +/-20%, mark 100, DCR 40mOhm max"')
    # Keep A4's larger courtyard. Draw the package on F.Fab at nominal size.
    for rect in records(f,'fp_rect',2):
        if 'F.Fab' in rect:
            f=f.replace(rect,rect.replace('4.15','3.55').replace('4.3)','3.3)'))
    # RORE land pattern, 7.80 total width and 2.90 gap. Pad centres at ±2.675.
    for p in records(f,'pad',2):
        if not num(p):
            assert 'F.Paste' in p
            f=f.replace(p,'')
            continue
        x= -2.675 if num(p)=='1' else 2.675
        q=p.replace('smd roundrect','smd rect').replace('2.41 0)', '2.675 0)').replace('(size 1.92 6.5)','(size 2.45 3.5)').replace('\n\t\t\t(roundrect_rratio 0.1)','')
        f=f.replace(p,q)
        # Nominal paste window, inset 0.10 mm on all sides.
        window=f'\t\t(pad "" smd rect (at {x} 0) (size 2.25 3.30) (layers "F.Paste") (uuid "{uid(ref(f)+num(p))}"))'
        f=f[:-2]+window+'\n\t)'
    return f

def generate():
    s=re.sub(r'^\t\(footprint .*?^\t\)$',lambda m:update(m[0]),A4,flags=re.M|re.S)
    s=s.replace('R5.0  A4','R5.0  A5')
    template,=[x for x in records(s,'gr_text') if '"L11"' in x]
    for r,y in [('L12',21.26),('L21',30.74)]:
        label=re.sub(r'\(uuid "[^"]+"\)',f'(uuid "{uid("silk"+r)}")',template.replace('"L11"',f'"{r}"').replace('(at 44 2.4 0)',f'(at 44 {y} 0)'))
        s=s.rstrip()[:-1]+'\n'+label+'\n)\n'
    board.write_text(s)
    subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--all-track-errors','--exit-code-violations','--save-board','-o','DRC.txt',board.name],cwd=root,check=True)
if __name__=='__main__':generate()
