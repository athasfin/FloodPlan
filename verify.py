"""Full-suite regression and time-step study. Run after build.py."""
import csv
from pathlib import Path
import numpy as np
from build import PLANS, OUT, csvfile
from floodplan.sim import simulate, geology
from floodplan.opt import value


def read(name):
    with Path(name).open(newline='') as f:
        return list(csv.DictReader(f))


def verify():
    old = read(OUT.parent/'fixtures/v02_history.csv')
    current = read(OUT/'plans.csv')
    if len(old) != 37*len(PLANS) or len(current) != len(PLANS):
        raise ValueError('Unexpected row count')
    checks = []
    for i, plan in enumerate(PLANS):
        history = simulate(plan, k=geology(), startup=10, legacy=True)
        baseline = old[37*i:37*(i+1)]
        if len(history)!=len(baseline):
            raise ValueError("Truncated simulation history")
        for a, b in zip(history, baseline):
            if not all(np.isfinite([a[k],float(b[k])]).all() for k in ("oil","water","peak","rf")):
                raise ArithmeticError("Nonfinite regression result")
            if (float(b['rate']),float(b['north']),int(b['day'])) != (plan.rate,plan.north,a['day']):
                raise ValueError('Mismatched fixture')
        def diff(key):
            return max(abs(a[key]-float(b[key])) for a,b in zip(history,baseline))
        errors = [diff(key) for key in ['oil','water','peak','rf']]
        if max(errors) > 1e-6:
            raise ArithmeticError(f'v0.2 regression in {plan}: {errors}')
        c = current[i]
        if (float(c['rate']),float(c['north'])) != (plan.rate,plan.north):
            raise ValueError('Incorrect plan order')
        fine = simulate(plan, refresh=5, cfl=.325, startup=.25)
        f = fine[-1]
        oil_pct = 100*abs(float(c['oil_m3'])/f['oil']-1)
        dp = abs(float(c['peak_bar'])-f['peak'])
        checks.append(dict(rate=plan.rate,north=plan.north,
            legacy_oil_max_abs_m3=errors[0],legacy_water_max_abs_m3=errors[1],
            legacy_peak_max_abs_bar=errors[2],legacy_rf_max_abs=errors[3],
            fine_oil_m3=f['oil'],fine_peak_bar=f['peak'],fine_margin_usd=value(fine),
            oil_diff_pct=oil_pct,peak_diff_bar=dp,
            changed_350_screen=(float(c['peak_bar'])<=350)!=(f['peak']<=350),
            fine_max_balance_m3=f['error'],fine_max_flow_m3d=f['flow_error']))
    csvfile('refinement.csv',checks)
    for key in ('legacy_oil_max_abs_m3','legacy_water_max_abs_m3','legacy_peak_max_abs_bar',
                'legacy_rf_max_abs','oil_diff_pct','peak_diff_bar','fine_max_balance_m3','fine_max_flow_m3d'):
        print('Maximum', key, max(r[key] for r in checks))
    print('Changed classification',sum(r['changed_350_screen'] for r in checks))
    print('Fine winner',max((r for r in checks if r['fine_peak_bar']<=350),
                             key=lambda r:r['fine_margin_usd'],default=None))
    for rows in (checks,current):
        if not all(np.isfinite(float(v)) for r in rows for v in r.values() if v not in ("True","False")):
            raise ArithmeticError("Nonfinite refinement result")
    ranked = [i for i,c in enumerate(current) if float(c["peak_bar"])<=350]
    if not ranked or any(r["changed_350_screen"] for r in checks):
        raise ArithmeticError("Pressure classification changed")
    if max(ranked,key=lambda i:float(current[i]["discounted_margin_usd"])) != max(
            ranked,key=lambda i:checks[i]["fine_margin_usd"]):
        raise ArithmeticError("Ranking winner changed at 350 bar")
    if any(max(r["fine_max_balance_m3"],r["fine_max_flow_m3d"],
               float(c["max_balance_error_m3"]),float(c["max_flow_error_m3d"]))>=1e-5
           for r,c in zip(checks,current)):
        raise ArithmeticError("Conservation gate failed")
    if any(r['oil_diff_pct']>.1 or r['peak_diff_bar']>2.5 for r in checks):
        raise ArithmeticError('Refinement screen failed')


if __name__ == '__main__':
    verify()
