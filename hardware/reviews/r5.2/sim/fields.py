"""2D quasi-electrostatic coupon extraction + local via-loop magnetostatics."""
import math
from mesh import *
import pandas as pd
from scipy.sparse.linalg import spsolve
from scipy.sparse import csr_matrix
from itertools import product

def cm(h,gap,step=10,er=4.2):
    # um. 2D node control volumes, relative flux conductance for each edge.
    x=np.arange(-1200,1600+gap+step,step)
    y=np.arange(-h,1200+step,step)
    X,Y=np.meshgrid(x,y)
    src=(X>=0)&(X<=200)&(Y>=0)&(Y<=40)
    adj=(X>=200+gap)&(X<=400+gap)&(Y>=0)&(Y<=40)
    free=~(src|adj)
    free[:,[0,-1]]=False; free[[0,-1]]=False
    m=X.size
    ix=np.arange(m).reshape(X.shape)
    a=np.r_[ix[:,:-1].ravel(),ix[:-1].ravel()]
    b=np.r_[ix[:,1:].ravel(),ix[1:].ravel()]
    mid=Y.ravel()[a]+Y.ravel()[b]
    eps=np.where(mid<0,er,np.where(mid==0,(1+er)/2,1.))
    K=coo_matrix((np.r_[eps,eps,-eps,-eps],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(m,m)).tocsr()
    idx=np.flatnonzero(free)
    v=src.ravel().astype(float)
    v[idx]=spsolve(K[idx,:][:,idx],-(K@v)[idx])
    Q=K@v
    assert np.max(abs(Q[idx]))<1e-10
    # F/m * 1e12 = fF/mm
    return -8.8541878*Q[adj.ravel()].sum()

def segments(s):
    for b in blocks(s,'segment'):
        yield net(b),re.search(r'\(layer "(.)',b)[1],np.array(point(b,'start')),np.array(point(b,'end')),float(re.search(r'\(width ([.\d]+)',b)[1])

def overlaps(s):
    seg=list(segments(s))
    for n,l,a,b,w in seg:
        if not any(k in n for k in 'WARN FAULT SCL SDA LINK MUTE PDN GOOD'.split()):continue
        delta=b-a
        length=np.linalg.norm(delta)
        u=delta/length
        for m,h,c,d,t in seg:
            if h!=l or not any(k in m for k in ('BCLK','LRCK','SDIN')):continue
            ortho=np.array([-u[1],u[0]])
            if abs(ortho@(d-c))>1e-6:continue
            gap=abs((c-a)@ortho)-(w+t)/2
            if gap>=.5-1e-7:continue
            i,j=sorted(((c-a)@u,(d-a)@u))
            overlap=min(length,j)-max(0,i)
            if overlap>1e-6:
                assert gap>=.19999 and t==w==.2,(gap,t,w)
                yield n,m,l,gap,overlap

def loopfield(distance,sep=1.32,z=2,n=80):
    # Unit current, rectangular filament between inner ground references
    p=np.array([[0.,0.,-.14],[0,0,-.14-sep],[distance,0,-.14-sep],[distance,0,-.14],[0,0,-.14]])
    x=np.linspace(-5,5,101)
    X,Y=np.meshgrid(distance/2+x,x)
    grid=np.stack([X,Y,X*0+z],-1)
    B=np.zeros_like(grid)
    for a,b in zip(p,p[1:]):
        dl=(b-a)/n
        for j in range(n):
            r=grid-(a+(j+.5)*dl)
            B+=np.cross(dl,r)/np.linalg.norm(r,axis=2)[:,:,None]**3
    return 100*np.linalg.norm(B,axis=2).max() # uT/A, mm
def loops(s):
    vs=[(net(v),point(v,'at')) for v in blocks(s,'via')]
    g=[xy for n,xy in vs if n=='GND']
    for n,xy in sorted(vs):
        if n not in ['BCLK','LRCK','SDIN']: continue
        q=min(g,key=lambda pt:math.dist(pt,xy))
        d=math.dist(q,xy)
        yield n,*xy,*q,d,d*1.32,loopfield(d),loopfield(d,n=40)
if __name__=='__main__':
    H=[80,140,200]; G=[200,250,300,350,400,450,500]
    C=np.array([[cm(h,g) for g in G] for h in H])
    print('nominal 300 um gap 10 and 5 um mesh',C[1,2],cm(140,300,5),flush=True)
    pd.DataFrame(C,index=H,columns=G).to_csv(root/'coupon.csv',index_label='h_um_gap_um')
    pairs=[]; fields=[]; totals=[]
    for key,path in [('R51',root.parent.parent/'r5.1/R51.kicad_pcb'),('Y',root/'Y.kicad_pcb'),('med',root/'med.kicad_pcb'),('R52',root.parent/'R52.kicad_pcb')]:
        s=path.read_text()
        local=[]
        for n,m,l,g,d in overlaps(s):
            local.append([key,n,m,l,g,d,*[d*np.interp(g*1000,G,c) for c in C]])
        pairs+=local
        fields+=[[key,*row] for row in loops(s)]
        totals.append([key,len(blocks(s,'via')),len(blocks(s,'segment')),sum(math.dist(a,b) for n,l,a,b,w in segments(s)),*np.array([r[5:] for r in local]).sum(0)])
    names=['parallel_mm',*[f'C{h}_fF' for h in H]]
    for fname,rows,labels in [('pairs',pairs,['case','control','I2S','layer','gap_mm',*names]),('routing',totals,['case','vias','segments','length_mm',*names]),('loops',fields,['case','net','x','y','gx','gy','spacing_mm','loop_mm2','peak_uT_A','coarse_uT_A'])]:
        df=pd.DataFrame(rows,columns=labels)
        df.to_csv(root/(fname+'.csv'),index=False,float_format='%.8g')
        if fname=='routing':print(df.round(4))
