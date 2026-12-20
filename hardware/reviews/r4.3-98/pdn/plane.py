import numpy as np,re,glob,zipfile
from PIL import Image,ImageDraw
from scipy.ndimage import label
z=zipfile.ZipFile(glob.glob("source/*zip")[0])
read=lambda ext:z.read(next(n for n in z.namelist() if n.endswith(ext))).decode()
im=Image.new('L',(1961,1961))
for poly in re.findall(r'G36\*(.*?)G37',read('.G2'),re.S):
 pts=[(round(int(x)/5000),round(-int(y)/5000)) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)',poly)]
 ImageDraw.Draw(im).polygon(pts,255)
a=label(np.asarray(im)>0)[0]
idx=np.argmax(np.bincount(a.ravel())[1:])+1
p=[]
for x,y in re.findall(r'^X([\d.]+)Y-([\d.]+)',read('Drill_PTH_Through.DRL').split('T01\n')[-1],re.M):
 x,y=float(x),float(y)
 if a[round(y*20),round(x*20)]==idx:p.append((x,y))
if __name__=='__main__':print(p)
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
# sheet resistance in squares referenced to Q1 output, measured in artwork coordinates
ports=[p[18:24],[(24.2,8.39)],[(38.75,8.15)],[(21.1,89.9)],[(5.11,79.85)],p[:3],p[4:7],p[8:11],p[12:15],p[16:17],p[17:18]]
def sheet(grid):
 mask=label((a==idx)[::grid,::grid])[0]
 mask=mask==np.argmax(np.bincount(mask.ravel())[1:])+1
 xy=np.argwhere(mask)[:,::-1]*grid/20
 ids=np.zeros(mask.shape,int)-1;ids[mask]=np.arange(len(xy))
 edges=np.vstack([np.c_[u.ravel(),v.ravel()] for u,v in [(ids[1:],ids[:-1]),(ids[:,1:],ids[:,:-1])]])
 i,j=edges[edges.min(1)>=0].T
 A=coo_matrix((np.repeat([1.,-1.],2*len(i)),(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(len(xy),)*2).tocsc()
 B=np.zeros((len(xy),len(ports)));tree=cKDTree(xy)
 for k,pts in enumerate(ports):
  for pt in pts:
   # annular contact around thermal-relief holes
   d,t=tree.query(pt,k=8 if k in (1,2,3,4) else 1)
   assert np.max(d)<2.25
   B[t,k]+=1/(len(pts)*np.size(t))
 B=(B[:,1:]-B[:,0:1])[1:]
 return B.T@splu(A[1:,1:]).solve(B)
if __name__=='__main__':
 for grid in [10,5]:
  S=sheet(grid);print(grid,S.diagonal().round(2));np.savetxt('sheet%d.csv'%grid,S,delimiter=',')
