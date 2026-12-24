"""Package only checked files. Do not place stencil data in the PCB upload."""
from prepare import *
from artwork import gerber
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from collections import Counter
import json

prod=root/'prod'
def load(k):
    found,=prod.glob('*.'+k)
    return found
def archive(name,files):
    p=root/('R52-'+name+'.zip')
    with ZipFile(p,'w') as z:
        for filename,blob in sorted(files.items()):
            info=ZipInfo(filename)
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,blob)
    with ZipFile(p) as z:
        assert z.testzip() is None and set(z.namelist())==set(files)
        for fn,data in files.items():assert z.read(fn)==data
    print(name, len(files), 'files. Archive readback OK')
def packages():
    frames=[load('gm1')]
    copper=[load(k) for k in 'gtl g1 g2 g3 g4 gbl gts gbs gto gbo'.split()]
    drills=[prod/f'R52-{s}.drl' for s in ('PTH','NPTH')]
    archive('PCB',{f.name:f.read_bytes() for f in frames+copper+drills})
    top=load('gtp');back=load('gbp')
    archive('SMT-Stencils',{f.name:f.read_bytes() for f in frames+[top,back]})
    src=top.read_text()
    # Remove just flashes under these component attributes. Keep D-code selections.
    later={'C1','C17','C27'}
    hand=[];skip=False
    for l in src.splitlines():
        if l.startswith('%TO.C,'):skip=l[6:-2] in later
        if l.startswith('%TD'):skip=False
        if not skip or l.startswith('D'):hand.append(l)
    data='\n'.join(hand)+'\n'
    a,b=gerber(src),gerber(data)
    assert len(a)==232 and len(b)==220
    assert [s[:-1] for s in a if s.ref not in later]==[s[:-1] for s in b]
    assert len({s.ref for s in b})==45
    archive('Hand-Stencil',{frames[0].name:frames[0].read_bytes(),'R52-Hand-F_Paste.gtp':data.encode()})
    print('Hand stencil: 45 devices, 220 apertures. C1/C17/C27 excluded. B.Paste excluded.')
if __name__=='__main__':packages()
