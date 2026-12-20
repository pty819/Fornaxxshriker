"""U3-to-U1/U2 two-branch lossless transmission line, idealized linear driver."""
from build import root,blocks,net,point,A2
import numpy as np
import pandas as pd
from itertools import product
from math import dist
names=['BCLK','LRCK','SDIN']
def geometry(board):
    shift=60-point(blocks(board,'gr_rect')[0],'end')[1]
    seg=blocks(board,'segment')
    vias=blocks(board,'via')
    def pos(b,k):
        x,y=point(b,k)
        return x,round(y+shift,5)
    rows=[]
    for name in names:
        driver=sum(dist(pos(b,'start'),pos(b,'end')) for b in seg if net(b)==name+'_DRV')
        front=[]; back=[]
        for b in seg:
            if net(b)!=name:continue
            (front if '"F.Cu"' in b else back).append([pos(b,'start'),pos(b,'end')])
        def walk(start,lines):
            length=0
            while True:
                for edge in lines:
                    if start in edge:
                        lines.remove(edge)
                        length+=dist(*edge)
                        start=edge[1-edge.index(start)]
                        if lines is back and start[0]==21.2:return length,start
                        break
                else:return length,start
        ends=[]
        for via in sorted([pos(b,'at') for b in vias if net(b)==name],key=lambda p:p[1]):
            a,chip=walk(via,front)
            assert chip[0]==25
            b,r=walk(via,back)
            ends.append([a,b,r])
        assert not front and not back
        # Second branch joins the first on / next to the resistor pad.
        stub=dist(ends[0][2],ends[1][2])
        assert stub<.9 and ends[0][2][0]==21.2
        rows.append([name,driver,stub,ends[0][1]-stub,ends[0][0],ends[1][1],ends[1][0]])
    return rows

# Time in ns, angular frequency in rad/ns, unit amplitude square wave, Gaussian transition.
dt=.01
t=np.arange(4096)*dt
w=2*np.pi*np.fft.rfftfreq(len(t),dt)
S=np.fft.rfft((t>=10)&(t<30))
def run(row,z,rd,c,tr,rs):
    name,pre,stub,b1,f1,b2,f2=row
    def line(l,v,i):
        theta=w*l*np.sqrt(3.2)/299.792458
        a=np.cos(theta); b=1j*np.sin(theta)
        return a*v+b*z*i,a*i+b*v/z
    def branch(b,f):
        v,i=line(f,1,1j*w*c*.001)
        i+=v*1j*w*.0003
        v+=1j*w*.85*i
        v,i=line(b,v,i)
        return 1/v,i/v
    a,i=branch(b1,f1); b,j=branch(b2,f2)
    v,i=line(stub,1,i+j)
    v,i=line(pre,v+rs*i,i)
    drive=S*np.exp(-.5*(tr*w/2.563)**2)/(v+rd*i)
    vals=[]
    for x in [a,b]:
        y=np.fft.irfft(drive*x)
        idx=np.where((t>6)&(t<20)&(y>=.5))[0][0]
        cross=t[idx-1]+dt*(.5-y[idx-1])/(y[idx]-y[idx-1])
        peak=y[(t>6)&(t<24)].max()
        settle=t[np.where((t>6)&(t<24)&(abs(y-1)>.05))[0][-1]]-10+dt
        vals.extend([100*(peak-1),cross-10,settle])
    return [name,z,rd,c,tr,rs,*vals,abs(vals[1]-vals[4])*1000]

if __name__=='__main__':
    geo=geometry((root/'R50-A3.kicad_pcb').read_text())
    assert geo==geometry(A2)
    pd.DataFrame(geo,columns=['net','pre_mm','stub_mm','U1_back_mm','U1_front_mm',
                              'U2_back_mm','U2_front_mm']).to_csv(root/'branches.csv',index=False,float_format='%.5f')
    results=[run(*args) for args in product(geo,[40,55,70],[12,25,40],[3,6,10],[.5,1,3],[0,22,33,47])]
    df=pd.DataFrame(results,columns=['net','Z0_ohm','Rd_ohm','Cin_pF','tr_ns','Rs_ohm',
                    'over_L_pct','delay_L_ns','settle_L_ns','over_R_pct','delay_R_ns','settle_R_ns','skew_ps'])
    df.to_csv(root/'si.csv',index=False,float_format='%.6g')
    df['maxOver']=df[['over_L_pct','over_R_pct']].max(axis=1)
    df['maxSettle']=df[['settle_L_ns','settle_R_ns']].max(axis=1)
    for data in [df.query('Z0_ohm==55 and Rd_ohm==25 and Cin_pF==6 and tr_ns==1'),df]:
        print(data.groupby('Rs_ohm')[['maxOver','maxSettle','skew_ps']].max().round(3))
