"""Board-level legend. All XY are top-view mm. Back text is mirrored in copper coordinates."""
def silk(land,parts,dnp,xy,records,uid):
    objects=[]
    used={'F':[],'B':[]}
    for r,b in land.items():
        side=parts[r][4]
        x,y=xy(b)
        a=b.split('(fp_rect')[1]
        l,t=xy(a,'start');u,v=xy(a,'end')
        used[side].append((x+l,y+t,x+u,y+v))
        if r in ['H1','H2','H3','J10']: used['B'].append((x+l,y+t,x+u,y+v))
        for p in records(b,'pad',2):
            if 'thru_hole' in p:
                dx,dy=xy(p);w,h=xy(p,'size')
                used['B'].append((x+dx-w/2,y+dy-h/2,x+dx+w/2,y+dy+h/2))
    def draw(side,item):
        objects.append(f'(gr_{item} (layer "{side}.SilkS") (uuid "{uid(side+item)}"))')
    def text(side,x,y,value,size=.86,angle=0):
        w=size*len(value)*1.05+.12;h=size+.25
        if angle:w,h=h,w
        used[side].append((x-w/2,y-h/2,x+w/2,y+h/2))
        align=' (justify mirror)' if side=='B' else ''
        draw(side,f'text "{value}" (at {x} {y} {angle}) (effects (font (size {size} {size}) (thickness {max(.15,round(size/6,3))})){align})')
    def line(s,x,y,a,b,w=.17):
        draw(s,f'line (start {x} {y}) (end {a} {b}) (stroke (width {w}) (type solid))')
        used[s].append((min(x,a)-w/2,min(y,b)-w/2,max(x,a)+w/2,max(y,b)+w/2))
    def dot(s,x,y):
        draw(s,f'circle (center {x} {y}) (end {x+.20} {y}) (stroke (width .15) (type solid)) (fill yes)')
        used[s].append((x-.3,y-.3,x+.3,y+.3))
    # Power terminal and both independent speaker returns
    for y,t in [(18,'L+'),(19.7,'GND'),(32.38,'+24V'),(34.23,'R-'),(47.1,'R+')]:
        text('F',56.42,y,t,1)
    text('F',50.9,1.25,'L-',1.0)
    for y,t in [(9.18,'L-'),(14.26,'L+'),(23.46,'GND'),(28.54,'24V'),(38.16,'R-'),(43.24,'R+')]:
        text('B',57.62 if y!=28.54 else 50.45,y,t,.92)
    text('F',5.2,7.32,'J9  ESP',1.0)
    text('F',3.98,8.56,'1',.84)
    dot('F',2.55,14.57)
    dot('B',2.52,14.57)
    text('B',4.95,11.96,'J9',1.0)
    text('B',4.95,39.97,'20 19',.84)
    text('F',4.88,46.8,'PS2',.9)
    for x,t in [(10.56,'IN'),(13.1,'G'),(15.64,'3V3')]:text('B',x,55.02,t,.8)
    for y,r in [(8.05,'C17'),(22.85,'C1'),(37.65,'C27')]:
        text('F',10.8,y-4.2,'+',1)
        text('F',10.8,y,r,.84,90)
        line('F',10.37,y+4.2,11.21,y+4.2,.19)
    for y in (12.25,39.75):
        dot('F',23.79,y-3.575)
        text('F',23.72,y,'U1' if y<20 else 'U2',.8,90)
        for j in [y-.35,y+.35]:
            line('F',35.79,j,38.67,j,.25)
        text('F',37.23,y-4.25,'D11' if y<20 else 'D21',.81)
        text('F',37.23,y+4.25,'D12' if y<20 else 'D22',.81)
    dot('F',38.26,23.72)
    text('F',36.75,29.31,'Q1',.82,0)
    for x,y in [(8.67,18.575),(8.67,40.175),(8.67,27.85),(9.91,46.45),(16.52,46.45),(20.08,46.64)]:
        dot('B',x,y)
    line('B',40.52,24.58,40.52,26.02,.23)
    for y,t in [(15,'U3'),(25.9,'U5'),(36.6,'U4')]:text('B',13,y,t,.86,90)
    for x,t in [(12,'U6'),(18.6,'U7'),(22.43,'U8')]:text('B',x,43.49,t,.8)
    text('B',47.4,23.67,'F1  5A',.84)
    text('B',36.98,15.4,'ACM8816',1.36)
    text('B',36.98,17.73,'R5.0  A4',1.02)
    text('B',36.98,36.29,'BTL',1.03)
    text('B',36.98,38.34,'NO SPK GND',.84)
    for x,y,t in [(57.53,30.49,'T1'),(34.86,27.54,'T2'),(18.97,52.12,'3V3'),(7.69,50.55,'GND'),(22.82,31.91,'SCL'),(26.51,32.22,'SDA'),(23.01,7.33,'24V')]:
        text('B',x,y,t,.82)
    for r in sorted(dnp):
        x,y=xy(land[r])
        if r=='R2':continue
        a=.155 if r.startswith('R') else .295
        line('B',x-a,y-a,x+a,y+a,.15)
        line('B',x-a,y+a,x+a,y-a,.15)
    text('B',45.1,50.46,'R2 DNP',.8)
    # Place extra designators only in immediately adjoining free space.
    def free(s,x,y,w,h):
        a=x-w/2;b=y-h/2;c=x+w/2;d=y+h/2
        return min(a,b,60-c,56-d)>.38 and all(max(l-c,t-d,a-u,b-v)>.125 for l,t,u,v in used[s])
    for r in sorted(parts,key=lambda s:(s in dnp,s[0]!='L',s)):
        if r[0] not in 'LCRD' or r in ['C17','C1','C27','D11','D12','D21','D22','R2']:continue
        row=parts[r];s=row[4];x,y,w,h=map(float,row[5:9])
        for p,q,ang in [(x,y-h/2-.75,0),(x,y+h/2+.75,0),(x-w/2-.75,y,90),(x+w/2+.75,y,90)]:
            a=.85*len(r)+.14;b=1.07
            if free(s,p,q,*((b,a) if ang else (a,b))):
                text(s,round(p,4),round(q,4),r,.8,ang)
                break
    return '\n'.join(objects)
