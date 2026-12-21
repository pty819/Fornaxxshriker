"""Package the two KiCad projects and the static acceptance records for offline use."""
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile
import hashlib
def save(name,files):
    with ZipFile(name,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for f in files:z.write(f)
    with ZipFile(name) as z:
        assert z.testzip() is None
        assert all(z.read(f)==Path(f).read_bytes() for f in files)
schematic=['schematic/'+s for s in ['Fornax51.kicad_sym','sym-lib-table','R51.kicad_pro','R51.kicad_sch','R51.pdf','erc.txt','pins.csv','comparison.txt']]
kit=['R51.kicad_pcb','R51.kicad_pro','R51-BOM.csv','R51-parts.csv','DRC.txt','check-saved.txt','audit.txt','bench.csv','README.md']+schematic
save('R51-KiCad.zip',kit)
files=sorted(set(kit+[p.name for p in Path('.').glob('R51-*') if p.suffix in ['.zip','.pdf','.csv','.png']]))
Path('SHA256SUMS.txt').write_text(''.join(hashlib.sha256(Path(f).read_bytes()).hexdigest()+'  '+f+'\n' for f in files))
