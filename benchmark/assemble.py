"""Assemble the paired reports after Flow runs. Keep raw inputs and binaries private."""
from pathlib import Path
import json
import numpy as np
from floodplan.sim import Plan, simulate
from floodplan.sim.egg import Egg
from .planning import CASES
from .score import EGG_HEADER, PLAN_HEADER, OUT, check, report


def save(name, rows, header):
    OUT.mkdir(parents=True,exist_ok=True)
    np.savetxt(OUT/name,rows,header=header,comments='',delimiter=',',fmt='%.12g')


def planning_reports():
    records = []
    for rate,north in CASES:
        h = simulate(Plan(rate,north/100))
        for r in h[1:]:
            records.append([rate,north,r['day'],r['oil'],r['water'],r['injected'],r['peak']])
    return np.array(records)


def collect():
    folder = Path('private/egg')
    egg_ref = np.loadtxt(folder/'summary.csv',delimiter=',')
    check(egg_ref,120,20)
    ref = []
    for rate,north in CASES:
        case = np.loadtxt(f'private/PLAN{rate}_{north}/summary.csv',delimiter=',')
        check(case,36,5)
        ref.extend([[rate,north,*row] for row in case])
    save('plans_opm.csv',ref,PLAN_HEADER)
    save('plans_floodplan.csv',planning_reports(),PLAN_HEADER)
    save('egg_opm.csv',egg_ref,EGG_HEADER)
    errors = {}
    for label,dt,cfl in [('floodplan',10,.78),('fine',5,.50)]:
        hist,vol,flow = Egg(folder).simulate(refresh=dt,cfl=cfl)
        check(hist,120,20)
        if vol>=1e-5 or flow>=1e-7:
            raise ArithmeticError(f'Conservation check failed: {vol}, {flow}')
        save('egg_'+label+'.csv',hist,EGG_HEADER)
        errors[label] = dict(max_phase_residual_m3=vol,max_local_flow_error_m3d=flow)
    (OUT/'balance.json').write_text(json.dumps(errors,indent=2)+'\n')
    results = report()
    (OUT/'scores.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    for key,vals in results.items():
        print(key, [k for k,v in vals.items() if not v['passed']])
    if not all(v['passed'] for group in results.values() for v in group.values()):
        raise ArithmeticError("Review benchmark differences in scores.json")


if __name__=='__main__':
    collect()
