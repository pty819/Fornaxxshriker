from run import *
d=pd.read_csv('scan.csv')
v=np.array(list(ranges.values()))[:,1]
out=[]
for case in 'ABCDEFG':
 for rise in [1,10,100,1000,5000]:
  for rv,lv,rg in [(85,160,65),(45,900,0),(85,160,0)]:
   u=v.copy();u[[0,1,2,-1]]=rv,lv,rg,rise
   res=run(case,u)
   out.append([case,rv,lv,rg,rise,res['hot_V'],res['inrush_A'],res['drop_mV']])
p=pd.DataFrame(out,columns='case Rpath Lfeed Rreg tau_us maxV maxA drop_mV'.split())
p.to_csv('source_test.csv',index=False)
print(p[p.tau_us.isin([1,1000])].pivot(index='case',columns=['tau_us','Rreg','Rpath'],values='maxV').round(2))
print(p[p.tau_us==1].pivot(index='case',columns=['Rreg','Rpath'],values='drop_mV').round(1))
for k in ['drop_mV','Z480R','Zx_10000','Vpp_100','Zr_2000']:
 m=d[d.id>0].pivot(index='id',columns='case',values=k)
 print(k,(m.div(m.A,axis=0)).quantile([.05,.5,.95]).round(3))
print(d[:6][['case','Zr_2000','Zr_10000','Zx_10000','Zx_480000','Z480L','Vpp_40','Vpp_200']].round(2).to_string(index=False))
