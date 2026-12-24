"""Compare to extracted R4.3 pad nets and independently check the bridge circuitry."""
import json, math
from prepare import root, xy, records, parts
def audit(nets,footprints,s):
    base=json.loads((root.parent/'r5.0-a1/baseline.json').read_text())
    orig={(r,n):v for r,b in base.items() for n,v in b[0].items()}
    assert len(nets)==400 and all(orig[key]==n for key,n in nets.items())
    assert set(orig)-set(nets)=={(r,p) for r in ['L11','L12','L21','L22'] for p in '34'}
    assert not any(orig[r] for r in set(orig)-set(nets))
    print('R4.3 extracted pad nets: all 400 retained pins agree, only 8 unused inductor lands removed.')
    def matches(ref,expected):
        actual={int(n):v for (r,n),v in nets.items() if r==ref}
        assert actual==dict(enumerate(expected,0 if ref in ('U1','U2') else 1)),(ref,actual)
    v='PVDD_24V'; g='GND'; d='AMP_3V3'
    matches('J1',['VIN_24V',g])
    matches('F1',['VIN_24V','VIN_FUSED'])
    matches('Q1',['REV_GATE','VIN_FUSED',v])
    matches('D2',[v,'REV_GATE'])
    matches('PS2',[v,g,d])
    for r in ('C17','C1','C27'):matches(r,[v,g])
    matches('J9','ESP_BCLK GND ESP_LRCK GND ESP_SDIN GND ESP_SCL ESP_SDA ESP_IO_3V3 GND GND ESP_MUTE ESP_PDN_N ESP_L_WARN_N ESP_L_FAULT_N GND ESP_PGOOD LINK_OE_N ESP_R_WARN_N ESP_R_FAULT_N'.split())
    ground=[xy(q) for q in records(s,'via') if '(net "GND")' in q]
    for i,c in enumerate(('L_','R_'),1):
        u=f'U{i}'; n=c+'SW_N';p=c+'SW_P'
        expect=[g,c+'VREG_DIG','LRCK','BCLK','SDIN','',c+'WARN_N',c+'FAULT_N','AMP_MUTE','SCL','SDA','AMP_PDN_N',g,
                c+'VREG_AVDD',g,c+'VREG_GVDD',g,v,c+'BSTN',n]+[v]*5+[n]*4+[g]*4+[p]*4+[v]*5+[p,c+'BSTP','',g,d,c+'PIN1',g]
        assert len(expect)==49
        matches(u,expect)
        matches(f'R{i}5',[d,c+'PIN1'])
        assert parts[f'R{i}5'][2]==('0805W8F4701T5E' if i==1 else '0805W8F1502T5E')
        for j,name in enumerate(['VREG_DIG','VREG_AVDD','VREG_GVDD'],2):
            matches(f'C{i}0{j}',[c+name,g])
        matches('J'+str(i+6),[c+'SPK_P',c+'SPK_N'])
        for j,pol in enumerate('PN'):
            sw=c+'SW_'+pol;spk=c+'SPK_'+pol;rc=c+'RC'+str(j+1)
            matches(f'C{i}0{j}',[c+'BST'+pol,sw])
            matches(f'D{i}{j+1}',[sw,g])
            matches(f'L{i}{j+1}',[sw,spk])
            matches(f'C{i}{j+3}',[spk,g])
            matches(f'R{i}{j+7}',[spk,rc])
            matches(f'C{i}{j+5}',[rc,g])
        x,y=xy(footprints[u])
        for t in (-1,1):
            assert sum(abs(q-x+2.0574)<1 and abs(a-y-2.63*t)<.001 for q,a in ground)==3
        def pin(r,k):
            f=footprints[r]
            pad,=[p for p in records(f,'pad',2) if p.split('"')[1]==k]
            return tuple(a+b for a,b in zip(xy(f),xy(pad)))
        dist=math.dist(pin(u,'15'),pin(f'C{i}04','1'))
        assert dist<1.411
        print(f'{u}: 49 pins incl. pad 0, three VREG paths, bootstraps, BTL clamp/LC/RC polarity, ADR OK. Six GND vias flanking EP. Pin 15 to C{i}04.1 centres {dist:.4f} mm.')
    print('J1 power path, electrolytic polarity, PS2 and J9 pin order OK. Separate schematic ERC and pin comparison in schematic/')
