"""Inspect standard Egg inputs from the MRST archive without extracting executable files."""
import zipfile
import hashlib
from pathlib import Path
from urllib.request import urlopen

out=Path('private/egg')
out.mkdir(parents=True,exist_ok=True)
url='https://www.sintef.no/globalassets/project/mrst/egg.zip'
path=out.parent/'egg.zip'
if not path.exists():
    with urlopen(url,timeout=90) as r:
        path.write_bytes(r.read(120_000_000))
print(hashlib.sha256(path.read_bytes()).hexdigest(),path.stat().st_size)
with zipfile.ZipFile(path) as z:
    names = [p for p in z.namelist() if 'ecl' in p.lower() and '__MACOSX' not in p]
    print(names[:24])
    print(z.namelist()[:15])
    for p in names:
        name=Path(p).name
        if name.upper().endswith(('.DATA','.INC')):
            b=z.read(p)
            (out/name).write_bytes(b)
            print(name,len(b),hashlib.sha256(b).hexdigest())
            if name.endswith('.DATA'):
                print(' '.join(line.split('--')[0].strip() for line in b.decode('latin1').splitlines())[:6500])
