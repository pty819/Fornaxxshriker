"""Optional geometric I2S screen. Run with KiCad 10 pcbnew Python bindings.
Keep copper and placements fixed. This is not a field solver or an exhaustive router.
"""
import math
from pathlib import Path
import pcbnew as p

b=p.LoadBoard(str(Path(__file__).with_name("R51.kicad_pcb")))
def pos(v):
    return (round(v.x/1e6,6),round(v.y/1e6,6))
def distance(a,c,q):
    dx,dy=c[0]-a[0],c[1]-a[1]
    f=min(1,max(0,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
    return math.dist(q,(a[0]+dx*f,a[1]+dy*f))

vias=[]; ground=[]; signals=[]; pads=[]; tracks=[]
for t in b.GetTracks():
    if isinstance(t,p.PCB_VIA):
        xy=pos(t.GetPosition())
        vias.append((xy,t.GetDrillValue()/2e6,t.GetWidth(p.F_Cu)/2e6))
        if t.GetNetname()=='GND':ground.append(xy)
        if t.GetNetname() in ['BCLK','LRCK','SDIN']:signals.append((t.GetNetname(),xy))
    else:
        tracks.append((pos(t.GetStart()),pos(t.GetEnd()),t.GetWidth()/2e6))
for f in b.GetFootprints():
    for pad in f.Pads():
        k=pad.GetBoundingBox()
        pads.append((pos(k.GetOrigin()),pos(k.GetEnd())))
def free(q):
    # Conservative even at GND pads. Only screen for unoccupied copper.
    if any(math.dist(q,a)<max(.3+r+.2,.15+d+.25)-1e-7 for a,d,r in vias):return False
    if any(distance(a,c,q)<r+.5-1e-7 for a,c,r in local):return False
    x,y=q
    return not any(math.hypot(max(a-x,x-c,0),max(v-y,y-w,0))<.5-1e-7 for (a,v),(c,w) in pads)
print('R51   GND via OD 0.60 / drill 0.30 mm   grid 0.05 mm   clearance 0.20 mm')
print('Search within 1.20 mm of each signal via. Pad bounding boxes include paste.')
print('Net   X_mm Y_mm   nearest_GND_mm   screened_sites')
for name,a in sorted(signals):
    local=[v for v in tracks if distance(v[0],v[1],a)<2+v[2]]
    count=sum(free((a[0]+i*.05,a[1]+j*.05)) for i in range(-24,25) for j in range(-24,25) if i*i+j*j<=24*24)
    print(name,*a,'  %.3f'%min(math.dist(a,q) for q in ground),'   ',count)
