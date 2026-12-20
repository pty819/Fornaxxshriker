"""BTL differential half circuit. Run with Python 3, no external dependencies."""
import csv, math, itertools
def gain(f,L,C,R,D,Cr=100,Zr=10):
    s=2j*math.pi*f
    Y=2/R+s*C*1e-9+1/(Zr+1/(s*Cr*1e-9))
    return -20*math.log10(abs(1+(D/1000+s*L*1e-6)*Y))
with open('R50-LC.csv','w',newline='') as f:
    table=csv.writer(f)
    table.writerow('R_ohm,L_uH,Ceff_nF,DCR_mohm,RC_nF,RC_ohm,20k_rel1k_dB,peak_rel1k_dB,f_peak_kHz,gain480k_dB,f_LC_kHz'.split(','))
    for r,l,c,d,cr in itertools.product([8,4],[10,8,12],[470,400,330,235,517],[29,25,45],[100,95,105]):
        def g(f):return gain(f,l,c,r,d,cr)
        base=g(1000)
        peak,freq=max((g(t)-base,t) for t in range(1000,200001,100))
        row=[r,l,c,d,cr,10,*[round(z,4) for z in [g(20000)-base,peak,freq/1000,g(480000),1e-3/(2*math.pi*math.sqrt(l*c*1e-15))]]]
        table.writerow(row)
        if l==10 and d==29 and cr==100:print(row)
