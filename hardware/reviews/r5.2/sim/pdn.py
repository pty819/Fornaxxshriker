"""24V screening model. Units mOhm, nH, uF, Hz. 1 A/channel split between bridges."""
from mesh import root
import numpy as np
import pandas as pd
from itertools import product
D=np.zeros((19,2))
D[[7,10],0]=D[[13,16],1]=.5
f=np.unique(np.r_[np.geomspace(100,1e7,1601),384000,480000,576000,768000,960000,1024000,1536000,2048000,1e6,5e6])
def model(case,h,inner=18,outer=35):
    with np.load(root/f'mesh-{case}-{h}.npz') as data:
        p,g,t,v=[data[k] for k in ['power','ground','front','barrels']]
    # Planes with assumed equal return sharing. Nominal effective sheet inductance.
    R=(p+.5*g)*(17.24/inner)+t*(17.24/outer)+.45*v
    L=(p+.5*g)*.65+t*.17+.42*v
    return R,L

def reduce(Z):
    return Z[...,:19,:19]-Z[...,:19,19:]@np.linalg.solve(Z[...,19:,19:],Z[...,19:,:19])

def impedance(pair,f,ceff=5,esr=45,esl=1,feed=160):
    R,L=pair
    s=2j*np.pi*f[:,None,None]
    Z=reduce(R+s*L*1e-6*esl)
    Z+=85+feed*s*1e-6+65*s/(s+2*np.pi*2000)
    Y=np.zeros((len(f),19),complex)
    def add(idx,c,r,l):
        Y[:,idx]+=1/(r+l*esl*s[:,:,0]*1e-6+1e9/(s[:,:,0]*c))
    add([0,1,2],470,esr,11)
    add([3,4,5,8,11,14,17],ceff,6,1.65)
    add([4,5,6,9,12,15,18],.09,18,1.05)
    return D.T@np.linalg.solve(np.eye(19)+Z*Y[:,None,:],Z@D)

def pulse(pair):
    # Periodic 1 A per channel, 10 us wide, 0.5 us 10-90% Gaussian edges.
    n=4096
    t=np.arange(n)*.025
    freq=np.fft.rfftfreq(n,2.5e-8)
    a=np.fft.rfft(((t>=20)&(t<30)).astype(float))*np.exp(-.5*(2*np.pi*freq*.5e-6/2.563)**2)
    z=np.zeros((len(freq),2),complex)
    z[0]=(D.T@(reduce(pair[0])+85)@D).sum(1)
    z[1:]=impedance(pair,freq[1:]).sum(2)
    return np.fft.irfft(a[:,None]*z,axis=0).max(0)
def metrics(z):
    peak=abs(z.sum(2)).max(1)
    i=np.argmax(np.where(f>=1e5,peak,-1))
    return [*peak[np.searchsorted(f,tones)],peak[i],f[i],max(abs(z[:,0,1]))]
tones=[384000,480000,576000,768000,1000000,1024000,1536000,2048000,5000000]
cols=[f'Z{int(t/1000)}k' for t in tones]+['Zpeak_100k_10M','peak_Hz','transfer_peak_100_10M']
if __name__=='__main__':
    rows=[]; scan=[]; curves={'Hz':f}
    for case,h in product(['R51','Y','med','R52'],[.2,.1]):
        pair=model(case,h)
        dc=(D.T@reduce(pair[0])@D).sum(1)
        z=impedance(pair,f)
        rows.append([case,h,*dc,*metrics(z),*pulse(pair)])
        if h!=.1:continue
        curves[case+'_L'],curves[case+'_R']=abs(z.sum(2)).T
        curves[case+'_transfer']=abs(z[:,0,1])
        for params in product([2,5,9],[25,45,120],[.6,1,1.7],[40,160,900]):
            scan.append([case,*params,*metrics(impedance(pair,f,*params))])
    results=pd.DataFrame(rows,columns=['case','grid_mm','DC_L_mV','DC_R_mV',*cols,'pulse_L_mV','pulse_R_mV'])
    sweep=pd.DataFrame(scan,columns=['case','Ceff_uF','bulk_mohm','L_scale','feed_nH',*cols])
    for name,d in [('results',results),('sweep',sweep),('Z',pd.DataFrame(curves))]:
        d.to_csv(root/(name+'.csv'),index=False,float_format='%.9g')
    print(results[['case','grid_mm','DC_L_mV','Z384k','Z1000k','Z5000k','Zpeak_100k_10M','peak_Hz','pulse_R_mV']].round(5))
