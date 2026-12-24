"""Check R5.2 source, exported RS-274X plots and drilled holes against versioned PCB files."""
from prepare import *
from artwork import *
from collections import Counter

def net(b):
    m=re.search(r'\(net "([^"]+)"\)',b)
    return m[1] if m else ''
def pinmap(s):
    return {(ref(b),num(p)):net(p) for b in records(s,'footprint')
            for p in records(b,'pad',2) if num(p)!=''}
def byname(b):
    return {ref(p):p for p in records(b,'footprint')}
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
    a,b=byname(A5),byname(s)
    assert a.keys()==b.keys() and len(b)==118
    moved={'C44','C45','U5','R42','R63','R64','TP7'}; assert {r for r in b if xy(a[r])!=xy(b[r])}==moved
    assert records(s,'gr_rect')==records(A5,'gr_rect')
    nets=pinmap(s)
    from compare import audit
    audit(nets,b,s)
    assert nets==pinmap(A5)==pinmap(A3) and sum(bool(n) for n in nets.values())==385
    assert len(set(nets.values())-{''})==61
    print('R52: 118 references, 385 assigned logical pins, 61 nets. Outline unchanged.',len(records(s,'segment')),'segments',len(records(s,'via')),'vias.')
    assert {r for r in b if ' dnp)' in b[r]}==dnp
    assert all('B.Paste' not in b[r] for r in dnp)
    assert all(a[r]==b[r] for r in a.keys()-moved)
    assert 'XAL7050' not in s
    for r in coils:
        assert mpn in b[r] and f'(gr_text "{r}"' in s
        assert sorted((xy(p),xy(p,'size')) for p in records(b[r],'pad',2) if num(p))==[((x,0),(2.45,3.5)) for x in [-2.675,2.675]]
    print('All four 10 uH RORE EPC0650-100M-TK land patterns: 2.45 x 3.50 mm, 5.35 mm pitch. 111 fixed footprints unchanged, 7 moved.')
    get=lambda k: next((root/'prod').glob('*.'+k)).read_text()
    for layer,width,height in [('gtl',2.45,3.5),('gts',2.45,3.5),('gtp',2.25,3.3)]:
        hits=gerber(get(layer))
        for r in coils:
            x,y=xy(b[r])
            actual=sorted((round(p.x-x,5),p.y,p.w,p.h) for p in hits if p.ref==r)
            assert actual==[(dx,y,width,height) for dx in (-2.675,2.675)],(r,layer,actual)
        print(layer, '8 aligned EPC0650 apertures checked',width,height)
    holes,npth=drill_expected(s)
    for k,n,hits in [('PTH',30+len(records(s,'via')),holes),('NPTH',3,npth)]:
        actual=drills((root/'prod'/f'R52-{k}.drl').read_text())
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
