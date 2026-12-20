"""Validate A3 against A2 including SW/I2S, coordinates, mechanical gaps and DRC."""
from build import root,source,re,csv,point,net,blocks,move,delta,A2,subprocess
from itertools import combinations
import tempfile
from pathlib import Path
board=root/'R50-A3.kicad_pcb'
A3=board.read_text()
def footprints(s):
    return {re.search(r'\(property "Reference" "([^"]+)"',b)[1]:b for b in blocks(s,'footprint')}
def box(b):
    x,y=point(b,'at')
    rect=b.split('(fp_rect',1)[1]
    l,t=point(rect,'start')
    r,d=point(rect,'end')
    return x+l,y+t,x+r,y+d
def overlay(s):
    return {name:box(b) for name,b in footprints(s).items()}
def same(s,dy):
    def coords(b,tag):
        x,y=point(b,tag)
        return x,round(y+dy,6)
    def entry(b):
        return (net(b),re.search(r'\(layer "([^"]+)"',b)[1],coords(b,'start'),coords(b,'end'),re.search(r'\(width (\S+)\)',b)[1])
    nets={'ESP_BCLK','ESP_LRCK','ESP_SDIN','BCLK','LRCK','SDIN','BCLK_DRV','LRCK_DRV','SDIN_DRV'}
    return (sorted(entry(b) for b in blocks(s,'segment') if '_SW_' in net(b) or net(b) in nets),
            sorted((net(b),coords(b,'at')) for b in blocks(s,'via') if net(b) in nets))
def main():
    if not __debug__: raise RuntimeError("Run without -O to enable all checks")
    a=footprints(A2);b=footprints(A3)
    assert len(a)==118 and a.keys()==b.keys()
    pins={}
    for ref,fp in a.items():
        xy=' '.join(move(ref,*point(fp,'at')))
        assert re.sub(r'\(at [\d.-]+ [\d.-]+','(at '+xy,fp,count=1)==b[ref],ref
        for part in fp.split('\n\t\t(pad "')[1:]:
            key=ref,part.split('"')[0]
            n=net(part.split('\n\t\t)',1)[0])
            if n: assert pins.setdefault(key,n)==n
    assert len(pins)==385 and len(set(pins.values()))==61
    print('Footprints / assigned logical pins / named nets:',len(a),len(pins),len(set(pins.values())))
    assert same(A2,0)==same(A3,4)
    print('SW and I2S preserved after translation. SW segments:',sum('_SW_' in net(k) for k in blocks(A3,'segment')))
    print('Segments / vias / zones:',*[len(blocks(A3,k)) for k in ['segment','via','zone']])
    assert len(blocks(A3,'gr_rect'))==1 and point(blocks(A3,'gr_rect')[0],'end')==(60,56)
    for kind,i in [('BOM',5),('pads',4)]:
        with (source/f'R50-A2-{kind}.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.reader(f))
        for row in rows[1:]:row[i:i+2]=move(row[0],*map(float,row[i:i+2]))
        with (root/f'R50-A3-{kind}.csv').open(encoding='utf-8-sig') as f:
            assert list(csv.reader(f))==rows
    print('Both coordinate tables verified against A2 + movement list.')
    boxes=overlay(A3)
    for r,(x,y,u,v) in boxes.items():
        gap=min(x,60-u,y,56-v)
        assert gap>=.1,(r,gap)
        if r in delta: print(r,'center/origin',point(b[r],'at'),'to edge (envelope)',round(gap,4))
    for r,q in combinations(boxes,2):
        if point_side(b[r])!=point_side(b[q]) and not {q,r}&{'H1','H2','H3','J10'}:continue
        x,y,u,v=boxes[r];l,t,w,h=boxes[q]
        gap=max(x-w,y-h,l-u,t-v)
        assert gap>.119,(r,q,gap)
        if gap<.5 and (r in delta or q in delta):print('Envelope gap',r,q,round(gap,4))
    with tempfile.TemporaryDirectory() as tmp:
        for refill in (False,True):
            subprocess.run(['kicad-cli','pcb','drc','--all-track-errors','--exit-code-violations',
                            *(['--refill-zones'] if refill else []),'-o',str(Path(tmp)/'check.txt'),
                            str(board)],check=True,stdout=subprocess.DEVNULL)
            print('KiCad DRC passed','after refill' if refill else 'as saved')
def point_side(b):
    return re.search(r'\(layer "([FB]).Cu"',b)[1]
if __name__=='__main__':main()
