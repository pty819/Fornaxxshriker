"""Condense 2-D copper sheets to port matrices in units of squares.
Coordinates are in A2 mm. All voltages are differential at paired ports.
"""
from pathlib import Path
import re, csv, uuid, subprocess, sys
root=Path(__file__).resolve().parent
def blocks(text, kind):
    return re.findall(r'^\t\(' + kind + r'(?=\s).*?^\t\)$', text, re.M|re.S)
def net(b):
    m=re.search(r'\(net "([^"]+)"\)',b)
    return m[1] if m else ''
def point(b,attr):
    return tuple(map(float,re.search(r'\('+attr+r' ([\d.-]+) ([\d.-]+)',b).groups()))
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import label
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

def sheet(mask, pitch, ports, radii, origin=(0,0)):
    lab,_=label(mask)
    mask=lab==np.argmax(np.bincount(lab.ravel())[1:])+1
    xy=np.argwhere(mask)[:,::-1]*pitch+origin
    ids=np.full(mask.shape,-1,int)
    ids[mask]=np.arange(len(xy))
    edges=np.vstack([np.c_[u.ravel(),v.ravel()] for u,v in
                     [(ids[1:],ids[:-1]),(ids[:,1:],ids[:,:-1])]])
    i,j=edges[edges.min(1)>=0].T
    A=coo_matrix((np.repeat([1.,-1.],2*len(i)),(np.r_[i,j,i,j],np.r_[i,j,j,i])),
                 shape=(len(xy),)*2).tocsc()
    tree=cKDTree(xy)
    B=np.zeros((len(xy),len(ports)-1))
    for k,pts in enumerate(ports):
        for pt in pts:
            radius=radii[k]
            t=tree.query_ball_point(pt,radius+.45*pitch)
            assert len(t)>0,(pt,radius,tree.query(pt))
            if k: B[t,k-1]+=1/(len(pts)*len(t))
            else: B[t]-=1/(len(pts)*len(t))
    B=B[1:]
    solver=splu(A[1:,1:],permc_spec='COLAMD')
    return B.T@solver.solve(B)

pv='PVDD_24V'
def plane(board,layer,h,dy,ports,holes,rail=None):
    z=next(b for b in blocks(board,'zone') if f'(layer "{layer}.Cu")' in b and (not rail or net(b)==rail))
    assert z.count('(filled_polygon')==1
    path=re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)',z.split('(filled_polygon')[1])
    # 4x raster before point sampling, even-odd polygon with anti-pad cutouts
    img=Image.new('L',(round(61*4/h),)*2)
    draw=ImageDraw.Draw(img)
    draw.polygon([(round(float(x)*4/h),round((float(y)+dy)*4/h)) for x,y in path],1)
    mask=np.asarray(img)[::4,::4].copy()
    for x,y,d in holes:
        l=int((x-d)/h); r=int((x+d)/h)+2
        u=int((y-d)/h); v=int((y+d)/h)+2
        yy,xx=np.ogrid[u:v,l:r]
        mask[u:v,l:r][(xx*h-x)**2+(yy*h-y)**2<(d/2)**2]=0
    return sheet(mask,h,ports,[.88 if layer in ('In1','In3') else .295]+[.295]*(len(ports)-1))

def patch(seg,pads,holes,vs,dy,y,sgn,pitch):
    # local F.Cu around the five PVDD pins, both capacitors and via landings
    origin=(29,min(y,y+sgn*7)-.5)
    Y,X=np.mgrid[:round(8.1/pitch),:round(6/pitch)]*pitch
    X+=origin[0]; Y+=origin[1]
    mask=np.zeros(X.shape,bool)
    def trace(x1,y1,x2,y2,w):
        u=x2-x1; v=y2-y1
        t=np.clip(((X-x1)*u+(Y-y1)*v)/max(1e-12,u*u+v*v),0,1)
        mask[:]|=(X-x1-t*u)**2+(Y-y1-t*v)**2<=(w/2)**2
    for a,b,w in seg:
        if abs(a[1]-y)<7.5: trace(*a,*b,w)
    for x,j,w,h,oval in pads:
        if not (29<x<34 and abs(j-y)<7.5):continue
        if oval:trace(x,j-(h-w)/2,x,j+(h-w)/2,w)
        else: mask|=(abs(X-x)<=w/2)&(abs(Y-j)<=h/2)
    for x,j in vs:
        trace(x,j,x,j,.6)
        mask[(X-x)**2+(Y-j)**2<.15**2]=0
    chips=[(30.575+i*.65,y) for i in range(5)]
    caps=[(30.45,y-4.35),(31.74,y-1.68)] if sgn<0 else [(31.15,y+4.35),(32.42,y+1.68)]
    return sheet(mask,pitch,[[v] for v in vs]+[chips,[caps[0]],[caps[1]]],
                 [.29]*len(vs)+[.14,.46,.27],origin)

def extract(board,h):
    dy=60-point(blocks(board,'gr_rect')[0],'end')[1]
    def pos(b,k):
        x,y=point(b,k)
        return x,round(y+dy,6)
    vias={pos(v,'at'):net(v) for v in blocks(board,'via')}
    holes=[(*pos(v,'at'),float(re.search(r'\(drill ([.\d]+)',v)[1])) for v in blocks(board,'via')]
    pads=[]
    for fp in blocks(board,'footprint'):
        x,y=pos(fp,'at')
        for part in fp.split('\n\t\t(pad "')[1:]:
            p=part.split('\n\t\t)',1)[0]
            u,v=point(p,'at')
            if '(drill ' in p:
                holes.append((x+u,y+v,float(re.search(r'\(drill ([.\d]+)',p)[1])))
            if net(p)==pv and 'smd' in p:
                pads.append((x+u,y+v,*point(p,'size'),'smd oval' in p))
    seg=[(pos(b,'start'),pos(b,'end'),float(re.search(r'\(width ([\d.]+)',b)[1]))
         for b in blocks(board,'segment') if net(b)==pv and '"F.Cu"' in b]
    P=[[(x,33.62) for x in (39.1,39.9,40.7)]]
    G=[[(54.55,27.46)]]
    for y in (10.85,25.65,40.45):
        P.append([(17.25,y),(18.1,y)]+([(15.35,7.85)] if y==10.85 else []))
        G.append([(17.25,round(y+2.4,2)),(18.1,round(y+2.4,2))])
    P.extend([[(34.17,28.48)],[(27.62,27.9)],[(27.62,55.4)],[(21.35,51.04)]])
    G.extend([[(34,31.45)],[(28.49,27.9)],[(28.49,55.4)],[(20.2,50.82)]])
    parts=[]
    for d in (0,27.5):
        for sgn in (-1,1):
            y=round(16.25+d+4.6*sgn,2)
            vs=sorted([pt for pt,n in vias.items() if n==pv and 29<pt[0]<34 and
                       0<(pt[1]-y)*sgn<6.5 and pt[0] not in (30.08,30.23)])
            assert len(vs) in (2,3),vs
            parts.append((len(vs),patch(seg,pads,holes,vs,dy,y,sgn,h/5)))
            P.extend([[v] for v in vs])
            G.extend([[(35.1,round(16.25+d+t,3)) for t in (-.57,.57)],
                      [(32.12,7.3+d) if sgn<0 else (32.82,25.2+d)],
                      [(33.24,9+d),(34.09,9+d)] if sgn<0 else [(33.92,23.5+d),(34.77,23.5+d)]])
    for groups,n in [(P,pv),(G[1:],'GND')]:
        for group in groups:
            for x,y in group:assert vias.get((x,round(y,5)))==n,(x,y,n)
    Sp=plane(board,'In2',h,dy,P,holes)
    Sg=plane(board,'In1',h,dy,G,holes)
    # First 19 variables are load currents. The rest circulate between local vias.
    m=19+sum(n-1 for n,_ in parts)
    I=np.eye(m)
    feeds=list(I[:7]); front=np.zeros((m,m)); k=19
    for idx,(n,S) in enumerate(parts):
        ext=I[7+3*idx:10+3*idx]
        loop=I[k:k+n-1]; k+=n-1
        feeds.extend([ext.sum(0)-loop.sum(0),*loop])
        J=np.vstack([-loop,ext])
        front+=J.T@S@J
    T=np.array(feeds)
    return dict(power=T.T@Sp@T,ground=I[:19].T@Sg@I[:19],front=front,
                barrels=T.T@np.diag([1/len(p) for p in P[1:]])@T)
if __name__=='__main__':
    for case in sys.argv[1:]:
        path={'R51':root.parent.parent/'r5.1/R51.kicad_pcb','R52':root.parent/'R52.kicad_pcb'}.get(case,root/(case+'.kicad_pcb'))
        for h in (.2,.1):
            print(case,h,flush=True)
            np.savez(root/f'mesh-{case}-{h}.npz',**extract(path.read_text(),h))
