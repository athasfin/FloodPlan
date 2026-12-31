"""Pair reports by their exact dates. Refuse invalid, missing or misaligned data."""
from pathlib import Path
from .planning import CASES
import json
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT/'results/validation'
EGG_HEADER = ('day,oil_m3,water_m3,injection_m3,oil_m3d,water_m3d,injection_m3d,pressure_bar,'
              + ','.join(f'inj{i}_bhp_bar' for i in range(1,9)) + ','
              + ','.join(f'prod{i}_oil_m3d' for i in range(1,5)))
PLAN_HEADER = 'rate,north_pct,day,oil_m3,water_m3,injection_m3,peak_bar'


def check(a, count, width):
    if (a.shape!=(count,width) or not np.isfinite(a).all()
            or not np.array_equal(a[:,0],np.arange(1,count+1)*30)
            or (np.diff(a[:,1:4],axis=0)<-1e-6).any() or (a[:,1:4]<0).any()):
        raise ValueError("Bad shape, values, cumulative volumes or report dates")


def breakthrough(a):
    # Both simulators use the same interval-average water cut.
    increments = np.diff(a[:,1:3],axis=0,prepend=np.zeros((1,2)))
    liquid = increments.sum(axis=1)
    if np.any(liquid<=0):
        raise ValueError("Nonpositive production interval")
    hits = np.flatnonzero(increments[:,1]/liquid>.01)
    if not hits.size:
        raise ValueError("No 1% breakthrough in horizon")
    return int(a[hits[0],0])


def metrics(a,b,egg=True):
    """a = FloodPlan, b = OPM. Tolerances are in criteria.json files."""
    for x in (a,b):
        check(x,120 if egg else 36,20 if egg else 5)
    limits = json.loads((HERE/('criteria.json' if egg else 'planning_criteria.json')).read_text())
    o,w,i = 100*np.abs(a[-1,1:4]/b[-1,1:4]-1)
    values = dict(final_oil_relative_pct=o,final_water_relative_pct=w,
                  injection_relative_pct=i,
                  first_1pct_water_cut_difference_days=abs(breakthrough(a)-breakthrough(b)))
    diff = a-b
    if egg:
        rmse = np.sqrt(np.mean(diff**2,axis=0))
        values.update(field_oil_rmse_over_injection_pct=100*rmse[4]/636,
                      field_water_rmse_over_injection_pct=100*rmse[5]/636,
                      field_pressure_mae_bar=np.mean(abs(diff[:,7])),
                      injector_bhp_mae_bar=np.mean(abs(diff[:,8:16])),
                      worst_well_oil_rmse_over_reference_peak_pct=
                      100*np.max(rmse[16:]/b[:,16:].max(axis=0)))
    else:
        errors = np.diff(diff[:,1],prepend=0)/30
        values.update(peak_injector_cell_pressure_difference_bar=abs(diff[-1,4]),
                      oil_rate_rmse_over_injection_pct=100*np.sqrt(np.mean(errors**2))/(b[-1,3]/1080),
                      same_350_bar_classification=bool((a[-1,4]<=350)==(b[-1,4]<=350)))
    if values.keys()!=limits.keys() or not np.all(np.isfinite(list(values.values()))):
        raise ValueError("Missing or undefined metric")
    return {k:dict(value=float(values[k]) if type(v)!=bool else values[k], limit=v,
                   passed=bool(values[k]<=v if type(v)!=bool else values[k]==v))
            for k,v in limits.items()}


def load(file):
    return np.loadtxt(OUT/file,delimiter=',',skiprows=1)


def report():
    a,b,c = [load(f'egg_{x}.csv') for x in ('floodplan','opm','fine')]
    pa,pb = [load(f'plans_{x}.csv') for x in ('floodplan','opm')]
    if not np.array_equal(pa[:,:3],pb[:,:3]) or pa.shape!=(36*len(CASES),7):
        raise ValueError('Unpaired planning data')
    result = {'egg':metrics(a,b),'fine':metrics(c,b)}
    for start in range(0,len(pa),36):
        part=slice(start,start+36)
        rate,share=CASES[start//36]
        if not np.all(pa[part,:2]==[rate,share]):
            raise ValueError('Wrong control ordering')
        result[f'{rate}_{share}']=metrics(pa[part,2:],pb[part,2:],False)
    return result


if __name__=='__main__':
    data = report()
    (OUT/'scores.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    for name,rows in data.items():
        print(name, sum(r['passed'] for r in rows.values()),'of',len(rows))
        for k,r in rows.items():
            if not r['passed']:
                print('OUTSIDE LIMIT',k,r)
