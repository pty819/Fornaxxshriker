"""Check A4 source, shipped RS-274X plots, through drill hits, and optional ACME ASCII board."""
from prepare import *
from artwork import *
from collections import Counter
import sys,json
from zipfile import ZipFile
from pathlib import Path

def net(b):
    m=re.search(r'\(net "([^"]+)"\)',b)
    return m[1] if m else ''
def pinmap(s):
    return {(ref(b),num(p)):net(p) for b in records(s,'footprint')
            for p in records(b,'pad',2) if num(p)!=''}
def byname(b):
    return {ref(p):p for p in records(b,'footprint')}
def pad_signature(b):
    return Counter((num(p),*(round(z,4) for z in xy(p)+xy(p,'size')),p.split('smd ')[1].split()[0]) for p in records(b,'pad',2) if num(p))
def original_demo(path,items):
    rows=[]
    for l in Path(path).read_text(encoding='latin1').splitlines():
        if l.startswith(('|RECORD=Pad|','|RECORD=Component|')):
            rows.append(dict(x.split('=',1) for x in l.strip().split('|') if '=' in x))
    chip,=[r for r in rows if r.get('PATTERN')=='QFN48_FC' and r.get('SOURCEDESIGNATOR')=='U4']
    def mm(t):return float(t.removesuffix('mil'))*.0254
    assert float(chip['ROTATION'])==0
    vendor=Counter()
    for f in rows:
        if f.get('COMPONENT')!=chip['ID']:continue
        x=mm(f['X'])-mm(chip['X']);y=mm(chip['Y'])-mm(f['Y'])
        w=mm(f['XSIZE']);h=mm(f['YSIZE'])
        if int(float(f['ROTATION']))%180:w,h=h,w
        vendor[(f['NAME'],*[round(z,4) for z in (x,y,w,h)],{'ROUND':'oval','RECTANGLE':'rect'}[f['SHAPE']])]+=1
    assert sum(vendor.values())==57 and all(pad_signature(items[r])==vendor for r in ('U1','U2'))
    print('Vendor QFN48_FC U4 vs U1/U2: 57/57 each, number, XY, dimensions and shape agree at 0.0001 mm rounding.')
def drill_expected(s):
    holes={};npth={}
    for b in records(s,'via'):
        x,y=xy(b)
        holes[x,y]=float(re.search(r'\(drill (.*?)\)',b)[1])
    for b in records(s,'footprint'):
        x,y=xy(b)
        for p in records(b,'pad',2):
            if '(drill ' not in p:continue
            u,v=xy(p)
            out=npth if 'np_thru_hole' in p else holes
            out[round(x+u,3),round(y+v,3)]=float(re.search(r'\(drill (.*?)\)',p)[1])
    return holes,npth

def copper_check(layers,holes,npth,expected):
    # Build connected components of the actual plated artwork. Join the six layers
    # only at the measured drill locations. X2 names are checked after joining.
    void=union(disc(x,y,d/2) for (x,y),d in {**holes,**npth}.items())
    lands=[(pos,disc(*pos,d/2+.012)) for pos,d in holes.items()]
    parent={}
    def find(n):
        if n not in parent:parent[n]=n
        while n!=parent[n]:
            parent[n]=parent[parent[n]];n=parent[n]
        return n
    def join(i,j):parent[find(i)]=find(j)
    physical=[]
    for i,layer in enumerate(layers):
        sheet=union(p.g for p in layer)
        islands=split(diff(sheet,void))
        for pos,ring in lands:
            hit=[k for k,g in enumerate(islands) if intersects(g,ring)]
            assert len(hit)==1,(i,pos,hit)
            join((i,hit[0]),('via',pos))
        for p in layer:
            assert p.net,(i,p)
            hit=[k for k,g in enumerate(islands) if intersects(g,p.g)]
            assert len(hit)==1,(i,p,hit)
            name=p.net if p.net!='N/C' else ('NC',p.ref,p.pin)
            physical.append(((i,hit[0]),name))
        print('  L%d: %d copper primitives, %d conductive regions after drilling'%(i+1,len(layer),len(islands)))
    names=defaultdict(set);groups=defaultdict(set)
    for node,name in physical:
        names[find(node)].add(name);groups[name].add(find(node))
    assert all(len(v)==1 for v in names.values()),[v for v in names.values() if len(v)>1]
    assert all(len(v)==1 for v in groups.values()),[(n,len(v)) for n,v in groups.items() if len(v)>1]
    pins={(p.ref,p.pin):p.net if p.net!='N/C' else '' for l in [layers[0],layers[-1]] for p in l if p.pin}
    assert pins==expected,(set(pins.items())^set(expected.items()))
    print('X2 physical geometry: %d named nets + %d isolated NC pins. No open or cross-net component.'%
          (sum(isinstance(k,str) for k in groups),sum(isinstance(k,tuple) for k in groups)))

def check():
    assert __debug__
    s=board.read_text()
    a,b=byname(A3),byname(s)
    assert a.keys()==b.keys() and len(b)==118
    assert all(xy(a[r])==xy(b[r]) for r in b)
    assert all(records(s,t)==records(A3,t) for t in ('gr_rect','segment','via'))
    nets=pinmap(s)
    from compare import audit
    audit(nets,b,s)
    assert nets==pinmap(A3) and sum(bool(n) for n in nets.values())==385
    assert len(set(nets.values())-{''})==61
    print('A3 to A4: 118 positions, 385 assigned logical pins, 61 nets, 743 segments, 222 vias, 60 x 56 mm outline unchanged.')
    assert {r for r in b if ' dnp)' in b[r]}==dnp
    assert all('B.Paste' not in b[r] for r in dnp)
    if len(sys.argv)>1:original_demo(sys.argv[1],b)
    assert pad_signature(b['U1'])==pad_signature(b['U2'])
    assert all(sum(num(p)=='0' and xy(p,'size')==(2.8,4) and xy(p)==(-2.0574,0) for p in records(b[r],'pad',2))==1 for r in ('U1','U2'))
    for r in ('L11','L12','L21','L22'):
        assert sorted((xy(p),xy(p,'size')) for p in records(b[r],'pad',2) if num(p))==[((x,0),(1.92,6.5)) for x in [-2.41,2.41]]
    print('All four 10 uH XAL7050 land patterns: 1.92 x 6.50 mm, 4.82 mm pitch.')
    get=lambda k: next((root/'prod').glob('*.'+k)).read_text()
    holes,npth=drill_expected(s)
    for k,n,hits in [('PTH',252,holes),('NPTH',3,npth)]:
        actual=drills((root/'prod'/f'R50-A4-{k}.drl').read_text())
        assert len(actual)==len(hits)==n and {(x,y):d for x,y,d in actual}==hits
        print(k,n,'matched drill hits',sorted(Counter(hits.values()).items()))
    assert [(v.x,v.y) for v in gerber(get('gm1'))]==[(60,0),(60,56),(0,56),(0,0)]
    for side,face in [('t','F'),('b','B')]:
        m,p,t=[gerber(get('g'+side+c)) for c in 'spo']
        assert masks(m,p,t,face)>.15
        assert {i.ref for i in p}=={r for r,row in parts.items() if row[4]==face and row[1] in ['贴片','候选贴片']}
        assert all(x.ref not in dnp and not x.ref.startswith('TP') for x in p)
        for r in (dnp if side=='b' else set()):
            assert sum(k.ref==r for k in m)==2
        print('  paste:',len(p),'flashes for',len(set(k.ref for k in p)),'fitted SMDs. DNP/TP: zero.')
        if side=='t':
            for r in ('U1','U2'):
                x,y=xy(b[r]);openings=[a for a in p if a.ref==r]
                assert len(openings)==65
                for pin in ['0','19','30','42']:
                    lands=[a.g for a in m if a.ref==r and abs(a.x-x)<4 and abs(a.y-y)<4 and any(num(z)==pin and math.dist((x+xy(z)[0],y+xy(z)[1]),(a.x,a.y))<.0001 for z in records(b[r],'pad',2))]
                    metal=union(lands)
                    ink=[a.g for a in openings if intersects(metal,a.g)]
                    ratio=area(union(ink))/area(metal)
                    assert .5<=ratio<=.70 and len(ink)=={'0':6,'19':4,'30':3,'42':4}[pin]
                    print(' ',r,pin,len(ink),'apertures, paste coverage %.2f%%'%(ratio*100))
        vias=union(disc(x,y,d*.5) for (x,y),d in holes.items() if d<.5)
        print('  via drill edge to opening %.3f mm'%gap(vias,union(v.g for v in m)))
        assert gap(vias,union(v.g for v in m))>.075
    copper_check([gerber(get(k)) for k in ('gtl','g1','g2','g3','g4','gbl')],holes,npth,nets)
if __name__=='__main__':check()
