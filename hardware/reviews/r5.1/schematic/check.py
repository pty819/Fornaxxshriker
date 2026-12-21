"""Compare exported KiCad connectivity against raw PCB pads and the EasyEDA drawing."""
from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict, Counter
import csv, json, re, sys, hashlib, xml.etree.ElementTree as ET
from design import dnp,plan

base=Path(__file__).resolve().parent.parent
def drawing():
    z,=(base.parent/'r4.3-98').glob('*Project.zip')
    docs={}
    with ZipFile(z) as f:
        name,=[p for p in f.namelist() if p.endswith('.esch2')]
        for line in f.read(name).decode().splitlines():
            a,v=map(json.loads,line.strip()[:-1].split('||',1))
            if a['type']=='DOCHEAD':
                records=[]
                docs[v['uuid']]=(v['docType'],records)
            else:records.append((a['type'],a.get('id'),v))
    def attrs(items):
        out=defaultdict(dict)
        for t,i,v in items:
            if t=='ATTR':out[v['parentId']][v['key']]=v['value']
        return out
    page,=[d for t,d in docs.values() if t=='SCH_PAGE']
    a=attrs(page)
    wires={(v['startX'],v['startY']):a[v['lineGroup']]['NET'] for t,i,v in page if t=='LINE'}
    assert len(wires)==385
    pins={}
    for t,i,v in page:
        if t!='COMPONENT':continue
        assert v['rotation']==0 and not v['isMirror']
        r=a[i]['Designator'];sym=docs[a[i]['Symbol']][1];b=attrs(sym)
        for u,j,q in sym:
            if u!='PIN':continue
            k=(q['x']+v['x'],q['y']+v['y'])
            net=wires.pop(k,'')
            assert bool(net)!=(a[i+'-'+j].get('NO_CONNECT')=='yes')
            key=(r,b[j]['Pin Number'])
            assert key not in pins
            pins[key]=net
    assert not wires and len(pins)==408
    for r in ['L11','L12','L21','L22']:
        for p in '34':assert pins.pop((r,p))==''
    return pins

def pcb(path):
    # All numbered copper pads, including repeated exposed copper lands.
    raw=path.read_text()
    pads=defaultdict(list);names={};empty=set()
    for f in re.findall(r'^\t\(footprint .*?^\t\)$',raw,re.S|re.M):
        r=re.search(r'\(property "Reference" "([^"]+)"',f)[1]
        assert r not in names
        names[r]=f.split('"')[1]
        if re.search(r'\(attr [^)]*\bdnp\b',f):empty.add(r)
        for p in re.findall(r'^\t\t\(pad .*?^\t\t\)$',f,re.S|re.M):
            n=p.split('"')[1]
            net=re.search(r'\(net "([^"]+)"',p)
            if not n:
                assert not net and ('np_thru_hole' in p or '.Paste' in p)
                continue
            pads[r,n].append(net[1] if net else '')
    assert len(names)==118 and empty==dnp
    assert all(len(set(v))==1 for v in pads.values())
    return {k:v[0] for k,v in pads.items()},names,{k:len(v) for k,v in pads.items()}

def schematic(path):
    xml=ET.parse(path)
    comps={c.get('ref'):c for c in xml.findall('components/comp')}
    assert set(comps)==set(plan)
    assert {r for r,c in comps.items() if c.find('property[@name="dnp"]') is not None}==dnp
    names={r:c.findtext('fields/field[@name="BoardFootprint"]') for r,c in comps.items()}
    pins={}
    for n in xml.findall('nets/net'):
        name=n.get('name').removeprefix('/')
        if name.startswith('unconnected-'):
            assert len(n)==1 and 'no_connect' in n[0].get('pintype')
            name=''
        for item in n:
            k=item.get('ref'),item.get('pin')
            assert k not in pins
            pins[k]=name
    return pins,names

def check(path):
    assert __debug__
    refs=drawing()
    sch,foot=schematic(path)
    board,names,lands=pcb(base/'R51.kicad_pcb')
    old,old_names,old_lands=pcb(base.parent/'r5.0-a5/R50-A5.kicad_pcb')
    assert old_names==names and old_lands==lands
    assert {r for r in names if r not in foot}=={'H1','H2','H3'}
    assert all(names[r]==f for r,f in foot.items())
    spec={(r,p):data[2] for r,d in plan.items() for p,data in d.items()}
    for label,other in [('pin model',spec),('R4.3 drawing',refs),('A5 board',old),('R5.1 board',board)]:
        diff=set(sch.items())^set(other.items())
        if diff:raise ValueError((label,sorted(diff)))
    assert len(board)==400 and sum(map(bool,board.values()))==385
    assert len(set(board.values())-{''})==61
    population=Counter()
    for row in list(csv.reader((base/'R51-BOM.csv').open(encoding='utf-8-sig')))[1:]:
        assert int(row[1])==len(row[0].split())
        population.update(row[0].split())
    assert population==Counter(r for r in plan if r not in dnp and not r.startswith('TP') and r!='J10')
    with open('pins.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Ref','Pin','Function','Type','R43_esch2','R50_A5','R51_sch','R51_pcb','PadCount','DNP','Result'])
        for r,p in sorted(sch,key=lambda k:(k[0],int(k[1]))):
            k=r,p
            w.writerow([r,p,*plan[r][p][:2],*[a[k] or 'NC' for a in (refs,old,sch,board)],lands[k],int(r in dnp),'OK'])
    print('KiCad XML vs R5.1 PCB vs A5 PCB vs R4.3 EasyEDA schematic: 0 differences.')
    print('408 old contacts minus eight unused inductor lands = 400 logical pins.')
    print(f'{sum(lands.values())} numbered copper pads, 385 wired pins on 61 named nets, 15 isolated NC pins.')
    print('115 electrical references with matching board footprint IDs, 3 mechanical holes.')
    print('94 fitted, 13 DNP, 7 test points, 1 chassis. All fitted references unique.')
    print('Both channels, pins 0-48, 0x40 / 0x41 strap values checked separately by board audit.')
    print('No bench measurements. No factory CAM sign-off.')
if __name__=='__main__':check(sys.argv[1])
