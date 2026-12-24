"""Single-run KiCad 10 X2 artwork check. GEOS C API, mm, Y down.
Only supports this job's primitives; geometries live for the life of this process.
"""
import ctypes as c
import ctypes.util
import re, math
from collections import namedtuple, defaultdict
from itertools import combinations
lib=c.CDLL(c.util.find_library('geos_c'))
P=c.c_void_p; D=c.c_double; I=c.c_int
def fn(n,ret,*args):
    f=getattr(lib,n)
    f.argtypes=args;f.restype=ret
    return f
fn('initGEOS',None,P,P)(None,None)
read=fn('GEOSGeomFromWKT',P,c.c_char_p)
def wkt(s):
    g=read(s.encode())
    assert g,s[:40]
    return g
buff=fn('GEOSBuffer',P,P,D,I)
def buffer(g,r):
    q=buff(g,r,24)
    assert q
    return q
def disc(x,y,r):return buffer(wkt(f'POINT({x} {y})'),r)
def polygon(pts):
    if pts[-1]!=pts[0]:pts=pts+[pts[0]]
    return buffer(wkt('POLYGON(('+','.join(f'{x} {y}' for x,y in pts)+'))'),0)
def stroke(a,b,w):
    if a==b:return disc(*a,w/2)
    return buffer(wkt(f'LINESTRING({a[0]} {a[1]},{b[0]} {b[1]})'),w/2)
def flash(x,y,w,h,r):
    dx=max(0,w/2-r);dy=max(0,h/2-r)
    if min(dx,dy)<1e-7:return stroke((x-dx,y-dy),(x+dx,y+dy),2*r)
    a=polygon([(x-dx,y-dy),(x+dx,y-dy),(x+dx,y+dy),(x-dx,y+dy)])
    return buffer(a,r) if r else a
clone=fn('GEOSGeom_clone',P,P)
coll=fn('GEOSGeom_createCollection',P,I,c.POINTER(P),I)
combine=fn('GEOSUnaryUnion',P,P)
def union(gs):
    gs=list(gs)
    assert gs
    g=combine(coll(7,(P*len(gs))(*map(clone,gs)),len(gs)))
    assert g
    return g
diff=fn('GEOSDifference',P,P,P)
intersects=fn('GEOSIntersects',c.c_byte,P,P)
count=fn('GEOSGetNumGeometries',I,P)
member=fn('GEOSGetGeometryN',P,P,I)
def split(g):
    assert g and count(g)>0
    return [member(g,i) for i in range(count(g))]
area_f=fn('GEOSArea',I,P,c.POINTER(D))
dist_f=fn('GEOSDistance',I,P,P,c.POINTER(D))
def area(a):
    r=D();assert a and area_f(a,c.byref(r))
    return r.value
def gap(a,b):
    r=D();assert a and b and dist_f(a,b,c.byref(r))
    return r.value
Shape=namedtuple('Shape','ref pin net x y w h g')
def gerber(src):
    apertures={};result=[];pts=None;arc=False
    ref=pin=net=''
    assert '%FSLAX46Y46*%' in src and '%MOMM*%' in src and '%LPC' not in src
    for s in src.splitlines():
        m=re.fullmatch(r'%ADD(\d+)(RoundRect|C|R|O),([^*]+)\*%',s)
        if m:
            k=m[2];a=list(map(float,m[3].split('X')))
            if k=='RoundRect':
                assert a[-1]==0
                rad=a[0];w=2*(abs(a[1])+rad);h=2*(abs(a[2])+rad)
            else:
                w=a[0];h=a[-1];rad=0 if k=='R' else min(w,h)/2
            apertures[m[1]]=(w,h,rad)
        elif s.startswith('%TO.P,'):ref,pin=s[6:-2].split(',')[:2]
        elif s.startswith('%TO.C,'):ref=s[6:-2]
        elif s.startswith('%TO.N,'):net=s[6:-2]
        elif s=='%TD*%':ref=pin=net=''
        elif s=='G36*':pts=[]
        elif s=='G37*':
            result.append(Shape('','',net,0,0,0,0,polygon(pts)));pts=None
        elif s=='G02*':arc=True
        elif s=='G01*':arc=False
        elif s.startswith('D'):w,h,rad=apertures[s[1:-1]]
        elif s.startswith('X'):
            t=re.fullmatch(r'X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*',s)
            assert t,s
            x=int(t[1])/1e6;y=-int(t[2])/1e6
            if pts is not None:
                assert not arc and (not pts or t[5]=='1')
                pts.append((x,y))
            elif t[5]=='3':
                result.append(Shape(ref,pin,net,x,y,w,h,flash(x,y,w,h,rad)))
            elif t[5]=='1':
                assert w==h
                if arc:
                    # Only solid pin-1 dots in the two legend plots.
                    i=int(t[3])/1e6;j=-int(t[4])/1e6
                    assert j==0 and abs(abs(i)-w/2)<1e-6
                    g=disc(last[0]+i,last[1],w)
                else:g=stroke(last,(x,y),w)
                result.append(Shape('','',net,x,y,w,h,g))
            last=x,y
        elif s.startswith(('%ADD','G03','G37','%SR','Y')):raise ValueError(s)
    return result
def drills(src):
    tools={};hits=[]
    for s in src.splitlines():
        if s.startswith('T'):
            if 'C' in s:
                k,d=s.split('C');tools[k]=float(d)
            else:d=tools[s]
        if s.startswith('X'):
            x,y=map(float,s[1:].split('Y'));hits.append((x,-y,d))
    return hits
def masks(mask,paste,silk,face):
    gs=union(m.g for m in mask)
    ms=split(gs)
    mg=min(gap(p,q) for p,q in combinations(ms,2))
    sg=min((gap(m.g,p.g),m.ref,round(p.x,2),round(p.y,2)) for m in mask for p in silk if abs(m.x-p.x)<7 and abs(m.y-p.y)<7)
    sg=(gap(gs,union(q.g for q in silk)),*sg[1:])
    pg=min((gap(p.g,q.g),p.ref,q.ref) for p,q in combinations(paste,2))
    outside=area(diff(union(p.g for p in paste),buffer(gs,.00005)))
    print(face,'mask dam, silk to mask, paste web (mm), paste outside mask (mm2)',round(mg,4),sg,pg,round(outside,7))
    assert mg>=.09999 and pg[0]>=.14999 and outside<1e-6
    return sg[0]
if __name__=='__main__':
    from pathlib import Path
    def read_layer(k):return gerber(next(Path('prod').glob('*.'+k)).read_text())
    for f in 'tb':
        m,p,s=map(read_layer,['g'+f+x for x in 'spo'])
        masks(m,p,s,f)
        print(sorted(set((x.ref,round(y.x,2),round(y.y,2)) for x in m for y in s if abs(x.x-y.x)<5 and abs(x.y-y.y)<5 and gap(x.g,y.g)<.15))[:34])
