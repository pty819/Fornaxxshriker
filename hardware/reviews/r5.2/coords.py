"""Validate frozen CSV positions and assembly anchors after rotating backside parts."""
from prepare import *
from collections import Counter
s=board.read_text()
observed=Counter()
for fp in records(s,'footprint'):
    r=ref(fp)
    x,y=xy(fp)
    angle=math.radians(float(re.search(r'\(at [-.\d]+ [-.\d]+(?: ([-.\d]+))?\)',fp)[1] or 0))
    for p in records(fp,'pad',2):
        if not num(p) and 'np_thru_hole' not in p:continue
        u,v=xy(p)
        X=x+math.cos(angle)*u+math.sin(angle)*v
        Y=y-math.sin(angle)*u+math.cos(angle)*v
        n=re.search(r'\(net "([^"]+)"',p)
        observed[(r,num(p),n[1] if n else '',round(X,5),round(Y,5))]+=1
csvpad=Counter((r,p,n,round(float(x),5),round(float(y),5)) for r,p,n,l,x,y,*_ in table(root/'R52-pads.csv')[1:])
assert observed==csvpad,(observed-csvpad,csvpad-observed)
anchors=table(root/'R52-SMD-anchors.csv')[1:]
for r,l,x,y,px,py,n,m in anchors:
    assert (r,'1',n,float(px),float(py)) in observed,r
print(len(anchors),'SMD pin-1 anchors and',sum(observed.values()),'pad/hole centres match the PCB.')
