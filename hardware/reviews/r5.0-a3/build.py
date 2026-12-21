"""Build the trimmed snapshot from the A2 board using KiCad 10 CLI."""
from pathlib import Path
import re, csv, uuid, subprocess, sys
root=Path(__file__).resolve().parent
source=root.parent/'r5.0-a2'
A2=(source/'R50-A2.kicad_pcb').read_text()
import hashlib
if hashlib.sha256(A2.encode()).hexdigest()!="a9518c2b3d471d3f1e12d5c157f93b05df18cf0fe6a73746ce5cdd616b6dda6a":
    raise ValueError("A2 snapshot changed. Recheck coordinates before extraction.")
def blocks(text, kind):
    return re.findall(r'^\t\(' + kind + r'(?=\s).*?^\t\)$', text, re.M|re.S)
def net(b):
    m=re.search(r'\(net "([^"]+)"\)',b)
    return m[1] if m else ''
def point(b,attr):
    return tuple(map(float,re.search(r'\('+attr+r' ([\d.-]+) ([\d.-]+)',b).groups()))
def fmt(x):
    return str(round(x,6)).removesuffix('.0')
delta={'H1':(0,3.6),'H2':(0,3.6),'J7':(0,.42),'C14':(0,.18),'R17':(.3,1.95),'C15':(-3.9,-2.0),
       'C53':(-21.25,1.9),'C54':(-21.15,1.45),'C55':(-21.1,2.8),'TP8':(-3.7,6.2)}
def move(ref,x,y):
    dx,dy=delta.get(ref,(0,0))
    return fmt(x+dx),fmt(y+dy-4)
def transform(m):
    b=m[0]; kind=m[1]
    if kind=='zone': b=b.split('\n\t\t(filled_polygon')[0]+'\n\t)'
    ref=None
    if kind=='footprint': ref=re.search(r'\(property "Reference" "([^"]+)"',b)[1]
    if kind=='segment' and net(b)=='L_SPK_P' and 8.7 in (point(b,'start')[1],point(b,'end')[1]):return ''
    if kind=='via' and point(b,'at')==(57.95,8.45):return ''
    def coord(k):
        tag=k[1]; x,y=map(float,k.group(2,3))
        if kind=='gr_rect' and y==0 or kind=='zone' and y<4:return k[0]
        n=ref
        if kind=='gr_text' and 'SPK L' in b: x,y=45,5.6
        if kind in ('segment','via'):
            if y==4.5:n='C53' if x<33 else 'C54'
            if y==3.6:n='C55'
            if y==3.45:n='TP8'
            if x==54.55 and y in (12.76,17.84):n='J7'
            if x==49.25 and y in (13.49,19.01):y=12.96 if y==13.49 else 18.48
            if y==22.68 and x in (52.3,49.4):n='C14'
            if (x,y)==(57.95,8.45):x,y=53.25,5.65
            elif (x,y)==(51.7,6.17):x,y=51.16,8.2
            elif y==8.45:n='C15'
            if y==8.7 and x==51:x,y=49.25,8.6
        return '('+tag+' '+' '.join(move(n,x,y))
    return re.sub(r'\((at|start|end|xy) ([\d.-]+) ([\d.-]+)',coord,b,count=int(kind in ('footprint','gr_text')))
def generate(opt):
    s=re.sub(r'^\t\((zone|via|segment|footprint|gr_text|gr_rect)(?=\s).*?^\t\)$',transform,A2,flags=re.M|re.S)
    extra=[]
    def line(a,b,w,net,layer='F.Cu'):
        extra.append(f'(segment (start {a[0]} {fmt(a[1]-4)}) (end {b[0]} {fmt(b[1]-4)}) (width {w}) (layer "{layer}") (net "{net}"))')
    def hole(x,y,net='GND'):
        extra.append(f'(via (at {x} {fmt(y-4)}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net "{net}"))')
    line((45.5,10.65),(46.3,11.45),.98,'L_SPK_P','B.Cu')
    line((46.3,11.45),(48.25,11.45),.98,'L_SPK_P','B.Cu')
    line((49.25,8.6),(51.3,10.65),.68,'L_RC1','B.Cu')
    hole(53.25,5.65)
    if opt:
        def widen(m):
            b=m[0]
            if net(b)!='PVDD_24V':return b
            x,y=point(b,'start')
            if x in (31.74,32.42) and '(width 0.65)' in b:
                b=b.replace('(width 0.65)','(width 1.1)')
            if x==30.575:b=b.replace('(width 0.38)','(width 0.45)')
            return b
        s=re.sub(r'^\t\(segment(?=\s).*?^\t\)$',widen,s,flags=re.M|re.S)
    if opt==2:
        for d in [0,27.5]:
            for x,y,u,v in [(30.45,7.3,30.45,5.45),(31.15,25.2,31.15,27.15)]:
                hole(u,v+d,'PVDD_24V')
                line((x,y+d),(u,v+d),.65,'PVDD_24V')
    for item in extra:
        s=s.rstrip()[:-1]+item[:-1]+f' (uuid "{uuid.uuid5(uuid.NAMESPACE_URL,"r50a3"+item)}"))\n)\n'
    return s
def tables():
    for kind,i in [('BOM',5),('pads',4)]:
        with (source/f'R50-A2-{kind}.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.reader(f))
        for row in rows[1:]:row[i:i+2]=move(row[0],*map(float,row[i:i+2]))
        with (root/f'R50-A3-{kind}.csv').open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows(rows)
if __name__=='__main__':
    opt=0 if '--cut' in sys.argv else 2 if '--extra' in sys.argv else 1
    p=root/('R50-A3.kicad_pcb' if opt==1 else 'extra.kicad_pcb' if opt else 'cut.kicad_pcb')
    p.write_text(generate(opt))
    if opt==1: tables()
    subprocess.run(['kicad-cli','pcb','drc','--all-track-errors','--refill-zones','--save-board','--exit-code-violations','-o',str(p.with_suffix('.txt')),str(p)],check=True)
