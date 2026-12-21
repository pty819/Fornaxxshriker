"""Rebuild the R5.1 snapshot. Work on a copy if you have edited it."""
import csv, hashlib, math, re, subprocess, uuid
from pathlib import Path
from collections import defaultdict

root=Path(__file__).resolve().parent
old=root.parent/'r5.0-a3'
board=root/'R51.kicad_pcb'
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
    return uuid.uuid5(uuid.NAMESPACE_URL,'ACM8816-R51-'+key)
def table(path):
    with open(path,encoding='utf-8-sig') as f:return list(csv.reader(f))
def save(name,rows):
    with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)
bom=table(old/'R50-A3-BOM.csv')[1:]
parts={r[0]:r for r in bom}
dnp={r[0] for r in bom if r[1]=='空焊'}

prev=root.parent/'r5.0-a5'
A5=(prev/'R50-A5.kicad_pcb').read_text()
assert hashlib.sha256(A5.encode()).hexdigest()=='b979719a36d49178357c00b75c2373baf1b0e1ab08deadb998099f6076f08bf0'
coils=('L11','L12','L21','L22')
mpn='EPC0650-100M-TK'
for r in coils:
    parts[r][1:4]=['贴片',mpn,mpn]
    parts[r][7:9]=['7.1','6.6']
if __name__=='__main__':
    assert A5.count('R5.0  A5')==1
    board.write_text(A5.replace('R5.0  A5','R5.1'))
