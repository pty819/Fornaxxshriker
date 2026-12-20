from pathlib import Path
import shutil,hashlib
for line in Path('SHA256SUMS').read_text().splitlines()[:3]:
 sha,item=line.split()
 dst=Path(item)
 dst.parent.mkdir(exist_ok=True)
 shutil.copyfile(Path('..')/dst.name,dst)
 assert hashlib.sha256(dst.read_bytes()).hexdigest()==sha, item
