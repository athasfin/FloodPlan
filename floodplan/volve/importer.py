"""Check both Volve workbook tabs before exporting derived monthly observations."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path
import csv
import json
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"results/volve"
SHA = "7e9f7056af9bb89e907ce1b05ec85090e611021e072b6ecd395b5641a0689da9"
URL = ("https://raw.githubusercontent.com/f0nzie/volve_eclipse_reservoir/"
       "0d34eaf1be7003a6c251dea938de3e3738501d71/inst/rawdata/Volve%20production%20data.xlsx")
VARS = ["oil","gas","water","injected"]


def save(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def audit(path):
    from openpyxl import load_workbook
    if sha256(path.read_bytes()).hexdigest()!=SHA:
        raise ValueError("Wrong workbook hash")
    wb = load_workbook(path,read_only=True,data_only=True)
    daily,monthly = wb.worksheets
    keys = set()
    series = defaultdict(lambda:[[] for _ in VARS])
    counts = Counter()
    flags = []
    for r in daily.iter_rows(min_row=2,values_only=True):
        date,well,role = r[0],r[3],r[22]
        if (date,well) in keys or r[5]!="VOLVE" or role not in ("production","injection"):
            raise ValueError("Unexpected daily key")
        keys.add((date,well))
        counts[role]+=1
        producer = role=="production"
        counts["role_conflicts"]+=int(r[23]!=("OP" if producer else "WI"))
        counts["missing_hours"]+=int(r[8] is None)
        counts["over_24h"]+=int((r[8] or 0)>24)
        if not producer:
            counts["missing_injection"]+=int(r[21] is None)
            counts["injection_bhp"]+=int(r[9] is not None)
        counts["production_with_wi_zero"]+=int(producer and r[21]==0)
        if (producer and r[21] not in (None,0)) or (not producer and any(v is not None for v in r[18:21])):
            raise ValueError("Mixed roles on one day")
        bucket = series[date.strftime("%Y-%m"),well]
        for j,v in enumerate(r[18:22]):
            if v is None:
                continue
            if not isfinite(v) or (v<0 and j!=2):
                raise ValueError("Invalid volume")
            if v<0:
                flags.append([date.date().isoformat(),well,v])
            bucket[j].append(v)
    rows,seen,gaps = [],set(),[]
    errors = defaultdict(list)
    for r in monthly.iter_rows(min_row=2,values_only=True):
        if r[0] is None:
            continue  # Units, aggregate and simulator footers
        key = (f"{r[2]:04d}-{r[3]:02d}",r[0])
        if key in seen or key not in series:
            raise ValueError("Monthly key mismatch")
        seen.add(key)
        row = dict(month=key[0],well=key[1])
        for name,values,m in zip(VARS,series[key],(r[5],r[6],r[7],r[9])):
            if m=="NULL":
                m=None
            if (m is None)!= (not values):
                gaps.append([*key,name,m])
                if name!="injected" or m!=0 or values:
                    raise ValueError("Unexpected missingness")
            elif values:
                delta=abs(fsum(values)-m)
                errors[name].append(delta)
                if delta>.01:
                    raise ValueError(f"{key} {name} mismatch")
            row[name]=None if m is None else round(m,6)
        row["injection_entries"]=len(series[key][3])
        rows.append(row)
    wb.close()
    if seen!=set(series) or len(keys)!=15634 or len(seen)!=526:
        raise ValueError("Incomplete archive")
    report=dict(sha256=SHA,counts=dict(counts),daily=len(keys),well_months=len(seen),
                negative_water=flags,missing_vs_zero=gaps,
                matched={k:len(v) for k,v in errors.items()},
                max_error={k:max(v) for k,v in errors.items()})
    return sorted(rows,key=lambda r:(r["month"],r["well"])),report


if __name__=="__main__":
    path=ROOT/"private/volve.xlsx"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urlopen(URL,timeout=90) as response:
            raw=response.read(3000000)
        if sha256(raw).hexdigest()!=SHA:
            raise ValueError("Download checksum mismatch")
        path.write_bytes(raw)
    rows,report=audit(path)
    save(OUT/"well_months.csv",rows)
    (OUT/"audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
