from mesh import *
import uuid
def make(board,feed,bus,via):
    def edit(m):
        b=m[0]
        if net(b)!=pv:return b
        x,y=point(b,'start')
        if x==30.575:return b.replace('(start 30.575 ',f'(start {30.575+(bus-.45)/2:.4f} ').replace('(end 33.175 ',f'(end {33.175-(bus-.45)/2:.4f} ').replace('(width 0.45)',f'(width {bus})')
        if x in (31.74,32.42):return b.replace('(width 1.1)',f'(width {feed})')
        return b
    s=re.sub(r'^\t\(segment\s.*?^\t\)$',edit,board,flags=re.M|re.S).replace('R5.1-Y','R5.2')
    if via:
        x,y=via
        uid=uuid.uuid5(uuid.NAMESPACE_URL,f'Fornax52:{via}')
        s=s.replace('\n\t(via\n',f'\n\t(via (at {x} {y}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net "GND") (uuid "{uid}"))\n\t(via\n',1)
    return s
if __name__=='__main__':
    for key,f,b,v in [('max',1.25,.8,(21.8,10.8)),('med',1.20,.7,(21.75,10.8)),('low',1.1,.6,(21.4,11.55))]:
        case=root/key
        case.mkdir(exist_ok=True)
        (case/'R52.kicad_pro').write_bytes((root.parent/'R52.kicad_pro').read_bytes())
        (case/'R52.kicad_pcb').write_text(make((root/'Y.kicad_pcb').read_text(),f,b,v))
        subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--save-board','--all-track-errors','--exit-code-violations','-o','drc.txt','R52.kicad_pcb'],cwd=case,check=True)
        result=(case/'R52.kicad_pcb').read_text()
        if key=='med':(root/'med.kicad_pcb').write_text(result)
        if key=='max':
            released=(root.parent/'R52.kicad_pcb').read_text()
            for k in ['segment','via','footprint','zone']:
                assert sorted(blocks(result,k))==sorted(blocks(released,k)),k
