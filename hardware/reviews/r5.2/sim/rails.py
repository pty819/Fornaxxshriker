"""3V3 positive plane only, unit-current driving point resistance at via lands."""
from mesh import *
import pandas as pd
rows=[]
for key,path in [('R51',root.parent.parent/'r5.1/R51.kicad_pcb'),('R52',root.parent/'R52.kicad_pcb')]:
    board=path.read_text()
    vias=blocks(board,'via')
    holes=[(*point(v,'at'),float(re.search(r'\(drill ([.\d]+)',v)[1])) for v in vias]
    for fp in blocks(board,'footprint'):
        for part in fp.split('\n\t\t(pad "')[1:]:
            p=part.split('\n\t\t)',1)[0]
            if '(drill ' in p:
                holes.append((*np.add(point(fp,'at'),point(p,'at')),float(re.search(r'\(drill ([.\d]+)',p)[1])))
    for rail,source in [('AMP_3V3',(15.64,53.25)),('ESP_IO_3V3',(3.98,24.73))]:
        pts=sorted([point(v,'at') for v in vias if net(v)==rail and point(v,'at')!=(19.5,49.7)])
        for h in (.15,.1):
            R=plane(board,'In3',h,0,[[source]]+[[p] for p in pts],holes,rail)*17.24/18
            assert np.min(np.linalg.eigvalsh(R))>0
            for q,r in zip(pts,R.diagonal()):
                rows.append([key,rail,h,*q,r])
df=pd.DataFrame(rows,columns=['case','net','grid_mm','x','y','mohm'])
df.to_csv(root/'rails.csv',index=False,float_format='%.8g')
print(df.groupby(['case','net','grid_mm']).mohm.max())
