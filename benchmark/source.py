"""Read Egg inputs from Equinor's FlowNet test dataset."""
import hashlib,tarfile
from pathlib import Path
from urllib.request import urlopen
import json

out=Path('private/egg')
out.mkdir(parents=True,exist_ok=True)
try:
    with urlopen("https://data.4tu.nl/v2/datasets/916c86cd-3558-4672-829a-105c62985ab2",timeout=15) as r:
        print("4TU",str(json.load(r).get('files'))[:950])
except Exception as e:
    print("4TU",e)
url='https://raw.githubusercontent.com/equinor/flownet-testdata/30d01907f0f8fea4483a12f7a3a2b499a2ea2330/egg/input_model/egg.tar.gz'
path=out.parent/'egg.tar.gz'
if not path.exists():
    with urlopen(url,timeout=90) as r:
        path.write_bytes(r.read(16000000))
if hashlib.sha256(path.read_bytes()).hexdigest()!='edbbcbb9aa22466a40b5f6dbd4554490b983b875c68bd67d2f1dd174b1a65413':
    raise ValueError('Archive mismatch')
with tarfile.open(path) as z:
    for name in ['EGG_MODEL_ECL.DATA','ACTIVE.INC','mDARCY.INC','SCHEDULE_NEW.INC']:
        b=z.extractfile('egg/'+name).read()
        (out/name).write_bytes(b)
        print(name,len(b),hashlib.sha256(b).hexdigest())
        if name.endswith('.DATA'):
            print(' '.join(line.split('--')[0].strip() for line in b.decode('latin1').splitlines())[:7000])
        else:
            print(b[:130])
