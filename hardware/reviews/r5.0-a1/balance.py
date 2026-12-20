import re,csv
from draft import *
def get_data():
 return {r:[side[r],*bounds(r)] for r in P}
def calc(boxes):
 for side0 in ['F','B']:
  for half in (0,30):
   yield sum(max(0,min(c,half+30)-max(a,half))*(d-b) for s,a,b,c,d in boxes.values() if s==side0)/18
def gap(boxes,r,q):
 _,x1,y1,x2,y2=boxes[r];_,x3,y3,x4,y4=boxes[q]
 return max(x3-x2,x1-x4,y3-y2,y1-y4)
def chan(boxes):
 return [min(gap(boxes,c,'J9') for c in ['C1','C17','C27']),min(gap(boxes,c,u) for c,u in [('C17','U1'),('C27','U2')]),gap(boxes,'C27','PS2'),min(gap(boxes,c1,c2) for c1,c2 in [('C1','C17'),('C1','C27')])]
def sw(out):
 return sorted(l for l in out if l.startswith('(segment') and '_SW_' in nn[int(re.search(r'\(net (\d+)\)',l)[1])-1])
if __name__=='__main__':
 b0=json.load(open('A0-geometry.json'))
 b1=get_data()
 assert set(b0['boxes'])==set(b1) and b0['sw']==sw(out)
 print("Identical SW segments:",len(sw(out)))
 with open('A0-A1.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['version','F_left_pct','F_right_pct','B_left_pct','B_right_pct','J9_can_mm','QFN_can_mm','PS2_can_mm','can_can_mm'])
  for key,bx in [('A0',b0['boxes']),('A1',b1)]:
   row=[key]+[round(v,3) for v in [*calc(bx),*chan(bx)]]
   print(row);w.writerow(row)
