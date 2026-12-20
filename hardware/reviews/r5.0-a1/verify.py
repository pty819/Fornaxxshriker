from read import *
import csv,re
k=open("R50-A1.kicad_pcb").read()
n0={(r,n):nt for r in parts for n,nt in nets[parts[r]].items()}
n1={}
placed=set()
for block in k.split('\n\t(footprint "R50_')[1:]:
 r=block.split('"')[0]
 placed.add(r)
 for pad in block.split('\n\t\t(pad "')[1:]:
  num=pad.split('"')[0]
  nt=re.search(r'\(net "([^"]+)"',pad.split('\n\t\t)')[0])
  if num:
   key=(r,num)
   val=nt.group(1) if nt else ''
   if key in n1:assert n1[key]==val
   n1[key]=val
assert set(parts)<=placed
missing=set(n0)-set(n1)
assert all(r.startswith('L') and i in ('3','4') and not n0[r,i] for r,i in missing)
assert all(n0[key]==v for key,v in n1.items())
print('R4.3 references',len(parts),'R5.0 footprints',len(placed))
print('Original unique ref/pin pairs',len(n0),'Matched pairs',len(n1),'Removed empty pins',sorted(missing))
print('Assigned pin pairs',sum(bool(v) for v in n1.values()),'Named nets',len(set(n1.values())-{''}))
print('Unique pin network check passed. Geometry, pin functions, ratings, footprints and schematic parity are not certified.')
