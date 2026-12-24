"""Two independent negative controls. Only temporary copies are mutated."""
import tempfile, shutil, subprocess, json, xml.etree.ElementTree as ET
from pathlib import Path
from check import check

src=Path('R52.kicad_sch').read_text()
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    for f in ['R52.kicad_pro','sym-lib-table','Fornax51.kicad_sym']:
        shutil.copy(f,t)
    # Simulate connecting U1.15 (regulator output) to the protected rail.
    s=src.replace('(label "L_VREG_GVDD"', '(label "PVDD_24V"',1)
    (t/'R52.kicad_sch').write_text(s)
    def run(*args):
        return subprocess.run(['kicad-cli','sch',*args,'R52.kicad_sch'],cwd=t,capture_output=True,text=True)
    result=run('erc','--format','json','--severity-all','--exit-code-violations','-o','test.json')
    issues=[v for sheet in json.loads((t/'test.json').read_text())['sheets'] for v in sheet['violations']]
    assert result.returncode and any(i['type']=='pin_to_pin' and i['severity']=='error' for i in issues),issues
    print('PASS  Inject U1.15 to PVDD_24V: ERC flags pin conflict.')
    # Swap only U1.2/3, leaving an electrically plausible graph.
    lines=src.splitlines()
    for old,new in [('LRCK','BCLK'),('BCLK','LRCK')]:
        i=next(i for i,line in enumerate(lines) if line.startswith(f'(label "{old}" (at 39.37 ') and ('243.84' if old=='LRCK' else '247.65') in line)
        lines[i]=lines[i].replace(old,new)
    (t/'R52.kicad_sch').write_text('\n'.join(lines)+'\n')
    assert run('erc','--severity-all','--exit-code-violations','-o','test.txt').returncode==0
    assert run('export','netlist','--format','kicadxml','-o','swap.xml').returncode==0
    try:check(t/'swap.xml')
    except ValueError as exc:
        assert {k for k,_ in exc.args[0][1]}=={('U1','2'),('U1','3')}
        print('PASS  Swap U1.2 and U1.3: clean ERC, pin comparison rejects both changes.')
    else:raise AssertionError('swapped inputs escaped the pin check')
