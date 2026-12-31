"""Read Egg inputs from Equinor's FlowNet test dataset."""
import hashlib,tarfile
from pathlib import Path
from urllib.request import urlopen
import re

out=Path('private/egg')
out.mkdir(parents=True,exist_ok=True)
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

# Restore the full vertical completions of the standard Egg specification.
deck=(out/"EGG_MODEL_ECL.DATA").read_text()
deck="\n".join(line.split("--")[0].strip() for line in deck.splitlines())+"\n"
a,b=deck.index("COMPDAT"),deck.index("WCONPROD")
connections,n=re.subn(r"\b(?:4\s+7|1\s+3)\s+'OPEN'", "1 7 'OPEN'",deck[a:b])
if n!=12:
    raise ValueError("Expected 12 full-height completions")
deck=(deck[:a]+connections+deck[b:]).replace("\nSUMMARY\n","\nSUMMARY\nFPR\n")
deck=re.sub(r'RPTSCHED\s+FIP\s+WELSPECS\s+WELLS\s*/','RPTSCHED\n FIP /', deck)
schedule=(out/'SCHEDULE_NEW.INC').read_text()
print(schedule[:520])
print(deck[deck.index("COMPDAT"):][:200])
(out/'STANDARD.DATA').write_text(deck)
