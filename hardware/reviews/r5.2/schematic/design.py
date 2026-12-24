"""R5.2 design intent. No PCB, BOM export or other netlist is read here.
Pin assignments follow ACM8816 V1.1, the R4.3 drawing and the R5 changes.
All dimensions in 100 mil units except text sizes in mm."""
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
import re, json
def ident(k):return str(uuid5(NAMESPACE_URL,'Fornaxxshriker/R51/'+str(k)))
def mm(v):return str(round(v*2.54,5))
def xy(x,y):return mm(x)+' '+mm(y)
root=ident('sheet')
symbols={};objects=[];plan={};dnp=set('C8 D1 R2 R63 R64 R67 R68 C53 C54 C55 C56 C57 C58'.split())
def put(s):
    objects.append(s[:-1]+' (uuid "'+ident(len(objects))+'"))')
def font(sz=1.13,align='',hide=False):
    return f'(effects (font (size {sz} {sz}))'+(f' (justify {align})' if align else '')+(' (hide yes)' if hide else '')+')'
def note(x,y,t,sz=1.4):
    put(f'(text "{t}" (exclude_from_sim no) (at {xy(x,y)} 0) {font(sz,"left")})')
def frame(x,y,w,h,t):
    put(f'(rectangle (start {xy(x,y)}) (end {xy(x+w,y+h)}) (stroke (width 0.25) (type default) (color 65 113 137 1)) (fill (type none)))')
    note(x+1.5,y+1.9,t,1.9)
def wire(a,b):
    put(f'(wire (pts (xy {xy(*a)}) (xy {xy(*b)})) (stroke (width 0) (type default)))')
def lab(x,y,sign,n):
    if n=='-':
        put(f'(no_connect (at {xy(x,y)}))')
        return
    wire((x,y),(x+sign*1.5,y))
    place='left' if sign>0 else 'right'
    put(f'(label "{n}" (at {xy(x+sign*1.5,y)} {0 if sign>0 else 180}) {font(1.2,place+" bottom")})')
def line(*pts):
    return '(polyline (pts '+' '.join('(xy '+xy(x,y)+')' for x,y in pts)+') (stroke (width 0.254) (type default)) (fill (type none)))'
def rect(x,y):
    return f'(rectangle (start {xy(-x,y)}) (end {xy(x,-y)}) (stroke (width 0.254) (type default)) (fill (type background)))'
def prop(k,v,x,y,hidden=False):
    return f'(property "{k}" "{v}" (at {xy(x,y)} 0) {font(1.22 if k=="Reference" else 1.09,"",hidden)})'
linked=set()
def junction(x,y):
    put(f'(junction (at {xy(x,y)}) (diameter 0) (color 0 0 0 0))')
def component(r,x,y,name,value,body,pins,h,small=False):
    assert r not in plan
    key='Fornax51:'+name
    prefix=re.match('[A-Z]+',r)[0]
    desc='';ins='';plan[r]={}
    for num,pn,typ,n,side,dy,w in pins:
        num=str(num)
        assert num not in plan[r]
        plan[r][num]=[pn,typ,n if n!='-' else '']
        desc+=f'(pin {typ} line (at {xy(side*w,-dy)} {180 if side>0 else 0}) (length {mm(1 if small else 2)}) (name "{pn}" {font(1.05)}) (number "{num}" {font(1.0)}))\n'
        ins+=f'(pin "{num}" (uuid "{ident(r+"."+num)}"))\n'
        if (r,num) not in linked:
            lab(x+w*side,y+dy,side,n)
    hide='(pin_numbers (hide yes)) (pin_names (offset 0) (hide yes))' if small else '(pin_names (offset 0.7))'
    base=f'{hide} (exclude_from_sim no) (in_bom yes) (on_board yes)\n'+prop('Reference',prefix,0,h+1)+prop('Value',name,0,-h-1)+prop('Footprint','',0,0,True)+prop('Datasheet','',0,0,True)+f'\n(symbol "{name}_0_1" {body})\n(symbol "{name}_1_1" {desc})'
    assert symbols.setdefault(key,base)==base,key
    tag='yes' if r in dnp else 'no'
    properties=prop('Reference',r,x,y-h-.7)+prop('Value',('DNP ' if r in dnp else '')+value,x,y+h+.75)+prop('BoardFootprint','R50_'+r,x,y,True)
    ib='no' if r.startswith('TP') or r=='J10' else 'yes'
    objects.append(f'(symbol (lib_id "{key}") (at {xy(x,y)} 0) (unit 1) (exclude_from_sim no) (in_bom {ib}) (on_board yes) (dnp {tag}) (uuid "{ident(r)}")\n{properties}\n{ins}(instances (project "R52" (path "/{root}" (reference "{r}") (unit 1)))))')
def pair(r,x,y,v,a,b):
    k=r[0]
    shape={'R':rect(1,.4),'C':line((-.16,-.75),(-.16,.75))+line((.16,-.75),(.16,.75))+line((-1,0),(-.16,0))+line((.16,0),(1,0)),
           'D':line((-.42,-.7),(-.42,.7))+line((.48,.65),(-.42,0),(.48,-.65),(.48,.65))+line((-1,0),(1,0)),
           'F':rect(1,.37)+line((-1,0),(1,0)),
           'L':''.join(f'(arc (start {xy(i,0)}) (mid {xy(i+.25,.25)}) (end {xy(i+.5,0)}) (stroke (width 0.24) (type default)) (fill (type none)))' for i in (-1,-.5,0,.5))}[k]
    if r in ('C1','C17','C27'):
        shape+=line((-.9,.55),(-.4,.55))+line((-.65,.3),(-.65,.8))
        k='CP'
    pnames=('K','A') if k=='D' else ('+','-') if k=='CP' else ('~','~')
    component(r,x,y,k,v,shape,[(1,pnames[0],'passive',a,-1,0,2),(2,pnames[1],'passive',b,1,0,2)],.86,True)
def tp(i,x,y,n):
    component('TP'+str(i),x,y,'Probe','', '(circle (center 0 0) (radius 0.35) (stroke (width 0.25) (type default)) (fill (type none)))'+line((-.35,0),(-1,0)),[(1,'~','passive',n,-1,0,2)],.7,True)
G='GND';V='PVDD_24V';A='AMP_3V3';E='ESP_IO_3V3';M='AMP_MUTE';P='AMP_PDN_N';N='LINK_OE_N';I='LINK_I2C_EN';X='ESP_PGOOD';Y='AMP_PGOOD'
def chip(r,x,y,v,ns,names,kinds,left,right,hw=5,pitch=1.5,zero=1):
    names=names.split();ns=ns.split() if isinstance(ns,str) else ns
    modes=dict(i='input',o='output',t='tri_state',b='bidirectional',s='passive',p='power_in',q='power_out',n='no_connect')
    assert len(ns)==len(names)==len(kinds) and sorted(left+right)==list(range(zero,len(ns)+zero)),r
    h=max(len(left),len(right))*pitch/2+.4
    pins=[]
    for side,seq in [(-1,left),(1,right)]:
        for j,num in enumerate(seq):
            i=num-zero
            pins.append((num,names[i],modes[kinds[i]],ns[i],side,pitch*(j-(len(seq)-1)/2)+(.25 if pitch==1.5 and len(seq)%2==0 else 0),hw+2))
    component(r,x,y,{'U1':'ACM8816','U2':'ACM8816','U6':'CN809S','U7':'CN809S'}.get(r,'Block_'+r),v,rect(hw,h),pins,h)
note(6,7,'FORNAXXSHRIKER    /    ACM8816    +    ESP32-P4M                                      R5.2    |    STEREO BTL    |    24 V DC',2.55)
note(159,7,'DESIGN REVIEW     /     DNP = OMIT     /     + ON ELECTROLYTIC PIN 1',1.31)
frame(5,10,224,29,'01    DC INPUT    /    PROTECTION    /    LOCAL SUPPLIES')
chip('J1',14,20,'24 V DC',['VIN_24V',G],'+24V GND','qq',[],[1,2],3,2)
linked.update([('F1','1'),('F1','2'),('Q1','2')])
wire((20.5,19),(29,19));wire((29,19),(29,18));wire((29,18),(38,18))
lab(42,18,1,'VIN_FUSED');wire((43.5,18),(63,18))
pair('F1',40,18,'5 A M2','VIN_24V','VIN_FUSED')
chip('Q1',68,19,'SUD50P06-15',['REV_GATE','VIN_FUSED',V],'G D S','ssq',[2,1],[3],3,2)
pair('D2',92,18,'12 V Zener',V,'REV_GATE')
pair('R1',92,24,'4k7','REV_GATE',G)
pair('D1',68,26,'SMCJ26A',V,G)
chip('PS2',124,19,'K7803M-1000R3',[V,G,A],'IN GND OUT','ppq',[1,2],[3],4,2)
for j,(r,v,n) in enumerate([('C3','10u',V),('C51','100n',V),('C7','22u',A),('C9','22u',A)]):
    pair(r,150+22*(j%2),18+6*(j//2),v,n,G)
for j,r in enumerate(['C17','C1','C27']):pair(r,17+18*j,27,'470u 50V',V,G)
for j in range(6):pair('C'+str(53+j),18+j*18,34,'10u',V,G)
for i,x,n in [(1,130,'VIN_24V'),(2,146,V),(8,162,V),(4,178,A),(5,190,G)]:tp(i,x,33,n)
chip('J10',198,19,'Chassis',['CHASSIS'],'TAB','s',[1],[],2)
pair('C8',215,18,'option','CHASSIS',G)
pair('R2',215,25,'link','CHASSIS',G)
note(196,32,'Chassis isolated by default.',1.25)
note(196,35,'VIN and GND driven at J1.',1.25)
frame(5,40,76,46,'02    J9    /    DIGITAL AUDIO & CONTROL')
chip('J9',25,57,'IDC20   /   2.54 mm',
['ESP_BCLK',G,'ESP_LRCK',G,'ESP_SDIN',G,'ESP_SCL','ESP_SDA',E,G,G,'ESP_MUTE','ESP_PDN_N','ESP_L_WARN_N','ESP_L_FAULT_N',G,X,N,'ESP_R_WARN_N','ESP_R_FAULT_N'],
'BCLK GND LRCK GND SDIN GND SCL SDA 3V3 GND GND MUTE PDN_N L_WARN L_FAULT GND PGOOD OE_N R_WARN R_FAULT','osososobqssooiisi iii'.replace(' ',''),list(range(1,21,2)),list(range(2,21,2)),4.5,2)
def buffer(num,x,y):
    f=num==3
    a=['ESP_BCLK','ESP_LRCK','ESP_SDIN','ESP_MUTE','ESP_PDN_N',G,G,G] if f else ['ESP_L_WARN_N','ESP_L_FAULT_N','ESP_R_WARN_N','ESP_R_FAULT_N']+['-']*4
    b=['BCLK_DRV','LRCK_DRV','SDIN_DRV',M,P]+['-']*3 if f else ['L_WARN_N','L_FAULT_N','R_WARN_N','R_FAULT_N']+[G]*4
    chip('U'+str(num),x,y,'CJ74LVC8T245BHN',[E,E if f else G]+a+[G]*3+b[::-1]+[N,A,A],
        'VCCA DIR A1 A2 A3 A4 A5 A6 A7 A8 GND GND GND B8 B7 B6 B5 B4 B3 B2 B1 OE_N VCCB VCCB',
        'pi'+('i' if f else 't')*8+'ppp'+('t' if f else 'i')*8+'ipp',[1,2,*range(3,11),11,12],[24,23,*range(21,13,-1),22,13],4,1.5)
buffer(3,61,57)
for i,n in enumerate(['BCLK','LRCK','SDIN']):pair('R'+str(60+i),20+23*i,75,'22R',n+'_DRV',n)
note(7,81,'J9.17 / 18 to ESP GPIO12 / 13 as INPUTS only. Do not use R4.2 firmware.',1.3)
note(7,84,'J9.9 supplies the ESP side only. Never bridge the two 3V3 rails.',1.3)
frame(82,40,74,46,'03    STATUS    /    I2C BUS SWITCH & PULL-UPS')
buffer(4,101,56)
chip('U5',138,54,'TMUX1511PWR',[I,'ESP_SCL','SCL',I,'ESP_SDA','SDA',G,'-','-',G,'-','-',G,A],
     'SEL1 S1 D1 SEL2 S2 D2 GND D3 S3 SEL3 D4 S4 SEL4 VDD','ississpssissip',[1,2,4,5,7,10,13],[14,3,6,8,9,11,12],4,2)
tp(6,132,65,'SCL');tp(7,147,65,'SDA')
for i,n in enumerate(['L_WARN_N','L_FAULT_N','R_WARN_N','R_FAULT_N']):pair('R'+str(48+i),96+i%2*22,71+i//2*5,'10k',n,A)
for j in range(2):
    for i,n in enumerate(['SCL','SDA']):pair('R'+str(63+i+j*4),132+15*j,71+5*i,'47k' if j else '4k7',n if j else 'ESP_'+n,A if j else E)
note(84,82,'No fitted I2C pull-ups. Check the host before fitting R63 / R64. Start at 100 kHz.',1.26)
frame(157,40,72,46,'04    SEQUENCING    /    DUAL POWER GOOD')
for i,n in enumerate([E,A]):
    chip('U'+str(6+i),172,48+8*i,'CN809S   CONSONANCE',[G,[X,Y][i],n],'GND RESET_N VCC','pop',[3,1],[2],3.5,1.5)
chip('U8',209,52,'AiP74LVC2G00YA8.TR',[X,Y,I,G,N,N,N,E],'1A 1B 2Y GND 2A 2B 1Y VCC','iiopi iop'.replace(' ',''),[1,2,5,6],[8,7,3,4],4,2)
for j,(i,a,b) in enumerate([(40,X,G),(41,Y,G),(42,N,E),(43,I,G),(44,'ESP_MUTE',E),(45,'ESP_PDN_N',G),(19,A,M),(16,P,G)]):
    pair('R'+str(i),168.5+17.5*(j%4),62+5*(j//4),'10k',a,b)
for j in range(9):
    pair('C'+str(40+j),168+13.5*(j%5),73+5*(j//5),'100n',A if j%2 else E,G)
note(159,83,'Both rails valid  ->  OE_N = 0 and I2C_EN = 1. U6 / U7 pin 2 is RESET_N.',1.23)
def amplifier(i,x,side):
    z=side+'_';s=str(i)
    frame(x,87,111,56,f'0{4+i}    {"LEFT" if i==1 else "RIGHT"}     /     0x4{i-1}    (7-bit)     /     BRIDGE OUTPUT')
    names=['EP_AGND','VREG_DIG','LRCK','BCLK','SDIN','SDOUT','WARN_N','FAULT_N','MUTE','SCL','SDA','PDN_N','NTC','VREG_AVDD','AGND','VREG_GVDD','AGND','AVCC','BSTN','OUTN']+['PVDD']*5+['OUTN']*4+['PGND']*4+['OUTP']*4+['PVDD']*5+['OUTP','BSTP','NC','AGND','DVDD','ADR','DGND']
    nets=[G,z+'VREG_DIG','LRCK','BCLK','SDIN','-',z+'WARN_N',z+'FAULT_N',M,'SCL','SDA',P,G,z+'VREG_AVDD',G,z+'VREG_GVDD',G,V,z+'BSTN',z+'SW_N']+[V]*5+[z+'SW_N']*4+[G]*4+[z+'SW_P']*4+[V]*5+[z+'SW_P',z+'BSTP','-',G,A,z+'PIN1',G]
    # One active driver per physical bridge output. Parallel contacts share that driver.
    kinds='pqiiiooo iibi iqpqppio'.replace(' ','')+'p'*5+'ssss'+'pppp'+'osss'+'ppppp'+'sinppip'
    left=[46,48,2,3,4,5,6,7,8,9,10,11,12,47,1,13,15,17,14,16,45,0,44,29,30]
    right=[43,42,36,35,34,33,37,38,39,40,41,31,32,20,21,22,23,24,28,27,26,25,19,18]
    chip('U'+s,x+20,111,'ACM8816QFR',nets,' '.join(names),kinds,left,right,6,1.5,0)
    for j,p in enumerate('PN'):
        sy=x+51; yy=95+j*20;sw=z+'SW_'+p;out=z+'SPK_'+p;rc=z+'RC'+str(1+j)
        # Draw each half-bridge as an actual circuit, with SW and SPK taps.
        for ref,pads in [('L'+s+str(1+j),'12'),('R'+s+str(7+j),'12'),('C'+s+str(3+j),'1'),('C'+s+str(5+j),'1'),('D'+s+str(1+j),'1')]:
            linked.update((ref,pad) for pad in pads)
        sx=sy+12
        wire((sy+3.5,yy),(sx,yy));junction(sx,yy)
        wire((sx,yy),(sy+21,yy))
        wire((sx,yy),(sx,yy+3))
        wire((sx,yy+3),(sy-5,yy+3));wire((sy-5,yy+3),(sy-5,yy+6));wire((sy-5,yy+6),(sy-2,yy+6))
        ox=sy+17
        wire((sy+25,yy),(sy+33,yy))
        put(f'(label "{out}" (at {xy(sy+33,yy)} 180) {font(1.2,"right bottom")})')
        wire((sy+33,yy),(sy+33,yy+3))
        wire((sy+33,yy+3),(ox,yy+3));wire((ox,yy+3),(ox,yy+6))
        wire((ox,yy+6),(sy+21,yy+6));junction(ox,yy+6)
        wire((ox,yy+6),(ox,yy+12));wire((ox,yy+12),(sy+21,yy+12))
        wire((sy+25,yy+12),(sy+41,yy+12))
        put(f'(label "{rc}" (at {xy(sy+25,yy+12)} 0) {font(1.2,"left bottom")})')
        pair('C'+s+'0'+str(j),sy,yy,'4u7',z+'BST'+p,sw)
        pair('D'+s+str(1+j),sy,yy+6,'SS58B',sw,G)
        pair('L'+s+str(1+j),sy+23,yy,'10uH EPC0650',sw,out)
        pair('C'+s+str(3+j),sy+23,yy+6,'470n X7R',out,G)
        pair('R'+s+str(7+j),sy+23,yy+12,'10R',out,rc)
        pair('C'+s+str(5+j),sy+43,yy+12,'100n C0G',rc,G)
    chip('J'+str(6+i),x+102,98,'BTL '+side,[z+'SPK_P',z+'SPK_N'],'+ -','ss',[1,2],[],2,3)
    note(x+87,114,'Floating load only.',1.3)
    note(x+87,117,'Do not ground either pin.',1.3)
    pair('R'+s+'5',x+50,107,'4k7' if i==1 else '15k',A,z+'PIN1')
    for j,(a,n) in enumerate([('DIG','1u'),('AVDD','1u'),('GVDD','10u')]):
        pair('C'+s+'0'+str(j+2),x+18+27*j,135,n,z+'VREG_'+a,G)
    for j,(code,val) in enumerate([('0','10u'),('1','100n'),('2','100n'),('8','10u'),('05','100n'),('06','100n'),('07','10u')]):
        pair('C'+s+code,x+12+j*15,140,val,A if code=='1' else V,G)
    note(x+81,134,'VREG pins for local bypass only.',1.2)
amplifier(1,5,'L')
amplifier(2,118,'R')
note(6,146,'BUILD    /    4 x RORE EPC0650-100M-TK     |     3 x 470uF 50V     |     13 DNP     |     7 probes     |     J10 chassis     |     H1-H3 mechanical NPTH only',1.44)
note(6,150,'CHECK    /    24V shared by PVDD and AVCC. Verify regulator temperature. SS58B and zener cathode on pin 1. Do not mix CN809S pinouts.',1.37)
note(6,154,'SOURCE    /    Electrical reference for pin comparison. R52 PCB is maintained separately. Use the released BOM for exact part numbers and population.',1.23)
assert len(plan)==115 and sum(map(len,plan.values()))==400
def library(embedded):
    return '\n'.join(f'(symbol "{key if embedded else key.split(":")[1]}" {v})' for key,v in symbols.items())
def write():
    Path('Fornax51.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+library(False)+')\n')
    Path('sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Fornax51")(type "KiCad")(uri "${KIPRJMOD}/Fornax51.kicad_sym")(options "")(descr "R5.2 electrical review")))\n')
    Path('R52.kicad_sch').write_text(f'''(kicad_sch (version 20250114) (generator "eeschema")
(uuid "{root}") (paper "A2")
(title_block (title "Dual ACM8816 | Electrical reference") (date "2026-12-24") (rev "R5.2") (company "Fornaxxshriker") (comment 1 "Engineering release  /  Bench validation pending"))
(lib_symbols {library(True)})
'''+ '\n'.join(objects)+'\n(sheet_instances (path "/" (page "1"))))\n')
if __name__=='__main__':write()
