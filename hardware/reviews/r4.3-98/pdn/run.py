"""R4.3 24 V PDN, differential port model, SI internally."""
import numpy as np,pandas as pd
from pathlib import Path
from scipy.stats import qmc
import glob
from plane import ports
S=np.loadtxt('sheet5.csv',delimiter=',')
bom=pd.read_csv(glob.glob('source/*BOM.csv')[0])
ref=pd.read_csv(glob.glob('source/*references.csv')[0]).set_index('位号')
names=['C1','C17','C27','C3','C107','C18','C207','C28','C10','C20']
assert set('、'.join(bom.loc[bom.iloc[:,2]=='1210B106K500NT'].iloc[:,0]).split('、'))==set(names[3:])
assert (ref.loc[names[:3]].iloc[:,1]=='ERF1HM681W30OT').all()
pd.DataFrame([[n,*ref.loc[n].iloc[3:5],*np.mean(p,axis=0)] for n,p in zip(names,ports[1:])],columns=['cap','body_x','body_y_up','model_port_x','model_port_y_down']).to_csv('ports.csv',index=False)
# mOhm, nH, mOhm, kHz, uF, mOhm, nH, ..., ratios
ranges={'Rpath':[45,85,180],'Lfeed':[40,160,900],'Rreg':[10,65,250],'fc':[0.3,2,15],'C10eff':[2,5,9],'Rml':[2,6,16],'Lml':[.8,2,5],'Lsq':[.5,1.4,2.5],'bulkC':[.8,1,1.2],'bulkR':[.55,1,3],'bulkL':[.5,1,2],'Rdam':[35,100,330],'loadA':[.5,1,2],'rise_us':[.15,1,10],'hot_us':[1,10,1000]}
freq=np.unique(np.r_[np.logspace(1,8,561),40,100,200,480000,960000,1440000,2400000])
t=np.geomspace(1e-9,.012,650)
D=np.zeros((10,2));D[4:6,0]=D[6:8,1]=.5
def run(case,v,save=False):
 r,l,g,fc,c,rm,lm,ls,cb,rb,lb,rd,amp,tr,th=v
 # 10uF + .1uF per PVDD cluster or AVCC tap; omit C11/21 (digital)
 caps=[(k,c,rm,lm) for k in range(3,10)]+[(k,.09,18,lm*.65) for k in range(4,10)]
 if case in 'ABCDG':
  b,es,el=dict(G=(470,45,11),A=(680,30,12),B=(1000,25,14),C=(470,45,11),D=(220,20,6))[case]
  caps.extend((k,b*cb,es*rb,el*lb) for k in range(int(case not in 'AG'),3))
 if case=='F':caps.append((0,4*c,rd+rm/4,2+lm/4))
 k,C,R,L=np.array(caps).T;N=len(k);P=np.eye(10)[:,k.astype(int)]
 # grounded mesh: positive i charges caps, d draws current. V = u - H*(P*i + D*d)
 O=np.ones_like(S)
 R0=(2*S+np.diag([1]*4+[.6]*4+[1.5]*2)+r*O)*1e-3
 H=(ls*S+np.diag([.7]*4+[.45]*4+[1]*2)+l*O)*1e-9
 G=g*1e-3;w=2*np.pi*fc*1e3;J=R0+G*O
 M=P.T@H@P+np.diag(L*1e-9);K=P.T@J@P+np.diag(R*.001)
 # states [cap currents, cap voltages, LPF of feed current], input [L,R,source]
 e=np.ones((N,1));I=np.eye(N)
 T=np.linalg.inv(M)
 A=np.block([[-T@K,-T,T@e*G],[np.diag(1e6/C),I*0,e*0],[w*e.T,e.T*0,np.array([[-w]])]])
 B=np.vstack([T@np.c_[-P.T@J@D,e],np.zeros((N,3)),[w,w,0]])
 E=np.vstack([T@np.c_[-P.T@H@D,e*0],np.zeros((N+1,3))])
 U=np.c_[-J@P,0*P,np.ones(10)*G];V=np.c_[-H@P,0*P,np.zeros(10)]
 W=np.c_[-J@D,np.ones(10)];Y=np.c_[-H@D,np.zeros(10)]
 # substitute state y=x-E*u
 F=B+A@E;C0=D.T@(U+V@A);W0=D.T@(W+U@E+V@F);Y0=D.T@(Y+V@E)
 a,X=np.linalg.eig(A);assert a.real.max()<0
 h=np.linalg.solve(X,F);obs=C0@X
 s=2j*np.pi*freq[:,None];res=1/(s-a)
 Z=-(np.stack([(res*h[:,i])@obs.T+W0[:,i]+s*Y0[:,i] for i in range(2)],axis=2))
 assert np.max(abs(Z[:,0,1]-Z[:,1,0]))<1e-6
 # independent direct frequency checks
 for ix in (0,np.searchsorted(freq,480000),-1):
  q=s[ix,0];m=R0+q*H+G*O*q/(q+w)
  direct=D.T@(m-m@P@np.linalg.solve(P.T@m@P+np.diag(R*.001+q*L*1e-9+1e6/(q*C)),P.T@m))@D
  assert np.max(abs(direct-Z[ix]))<1e-6
 ex=np.exp(t[:,None]*a)
 def step(tau,u):
  z=1e6/tau;d=np.exp(-t*z)
  state=((ex-1)/a-(ex-d[:,None])/(a+z))*(h@u)
  volt=state@obs.T+np.outer(1-d,W0@u)+np.outer(z*d,Y0@u)
  feed=state@X[:N].sum(0)+(1-d)*(E[:N]@u).sum()+sum(u[:2])*(1-d)
  return volt.real,feed.real
 drop,_=step(tr,[amp/2,amp/2,0]);hot,feed=step(th,[0,0,24])
 # return pulse 1 A with 1us edges, nominal 0.4ms, linear bidirectional source
 rv,_=step(1,[-.5,-.5,0]);ret=rv-np.stack([np.interp(t-.0004,t,f,left=0) for f in rv.T],axis=1)
 z=np.abs(Z)*1000;right=z[:,1,1];band=(freq>=1000)&(freq<=200000)
 def at(f):return np.searchsorted(freq,f)
 peak=np.where(band)[0][right[band].argmax()]
 # RMS ripple from in-phase tone plus independent 480kHz stress (1A rms total)
 def loss(f,irms):
  q=2j*np.pi*f;u=np.array([irms/2,irms/2,0]);ic=(X@((h@u)/(q-a))+E@u)[:N]
  return abs(ic)**2*R
 losses=loss(100,14/21.6/np.sqrt(2))+loss(480000,1)
 if save:
  pd.DataFrame(dict(Hz=freq,L_mOhm=z[:,0,0],R_mOhm=right,transfer_mOhm=z[:,0,1],R_phase=np.angle(Z[:,1,1],deg=True))).to_csv(case+'_AC.csv',index=False)
  pd.DataFrame(dict(us=t*1e6,L_drop_mV=-drop[:,0]*1000,R_drop_mV=-drop[:,1]*1000,hot_R_V=hot[:,1],hot_feed_A=feed,return_R_mV=ret[:,1]*1000)).to_csv(case+'_time.csv',index=False)
  pd.DataFrame(caps,columns=['port0','uF','mOhm','nH']).assign(loss_mW=losses).to_csv(case+'_caps.csv',index=False)
 ans=dict(peak_mOhm=right[peak],peak_Hz=freq[peak],Z480L=z[at(480000),0,0],Z480R=right[at(480000)],cross480=z[at(480000),0,1],drop_mV=-drop.min()*1000,hot_V=hot.max(),inrush_A=feed.max(),return_mV=ret.max()*1000,loss_mW=losses.sum(),maxcap_mW=losses.max(),loadratio=right[freq<20000].max()*.001*40/576)
 for f in [40,100,200,2000,10000,20000,480000,960000,1440000,2400000]:
  ans['Zr_'+str(f)]=right[at(f)];ans['Zx_'+str(f)]=z[at(f),0,1]
  ans['Vpp_'+str(f)]=abs(Z[at(f),1].sum())*14/21.6*1000
 # two equal in-phase channel pairs 1000/1100 Hz, total 14W output, ideal resistors
 def sinus(f):
  q=2j*np.pi*f;u=np.array([.5,.5,0])
  return (obs@((h@u)/(q-a))+W0@u+q*Y0@u)[1]
 tones=np.array([abs(sinus(f))*k*14/21.6 for f,k in zip([100,2000,2100,2200],[1,.5,1,.5])])
 ans['IMdrive_mVrms']=np.linalg.norm(tones)*1000/np.sqrt(2)
 if save:
  tb=np.arange(0,.065,1e-6)
  # input (1-cos)*14/21.6, derivatives vanish at both endpoints
  def burst(tt):
   q=2j*np.pi*100;u=np.array([.5,.5,0])*14/21.6
   exb=np.exp(tt[:,None]*a);wave=np.exp(q*tt)
   return (((exb-1)/a-(wave[:,None]-exb)/(q-a))@((h@u)*obs[1])+(1-wave)*(W0@u)[1]-q*wave*(Y0@u)[1]).real
  y=burst(tb);j=tb>=.06;y[j]-=burst(tb[j]-.06)
  ans['burst_drop_mV']=-y.min()*1000;ans['burst_rebound_mV']=y.max()*1000
  pd.DataFrame(dict(ms=tb[::10]*1000,dV_mV=y[::10]*1000)).to_csv(case+'_burst.csv',index=False)
 return ans
if __name__=='__main__':
 b=np.array(list(ranges.values()));u=qmc.LatinHypercube(len(b),seed=8816).random(512)
 samples=np.vstack([b[:,1],b[:,0]*(b[:,2]/b[:,0])**u])
 rows=[]
 for i,v in enumerate(samples):
  for case in 'ABCDEFG':
   rows.append(dict(case=case,id=i,**dict(zip(ranges,v)),**run(case,v,i==0)))
   if i==0: print(case,*[round(rows[-1][k],3) for k in ['peak_mOhm','peak_Hz','Z480R','cross480','drop_mV','hot_V','inrush_A','return_mV','loss_mW','Vpp_100']])
 df=pd.DataFrame(rows);df.to_csv('scan.csv',index=False)
 df[df.id>0].groupby('case').quantile([.05,.5,.95]).to_csv('summary.csv')
 df.iloc[:7].to_csv('nominal.csv',index=False)
