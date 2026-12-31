"""Rebuild data tables and the offline dashboard. Run from any directory."""
from pathlib import Path
import csv
import json
import numpy as np
from floodplan.opt import value
from phase1 import calculate
from benchmark.dashboard import bundle
from ensemble.forecast import bundle as uncertainty
from floodplan.surrogate.dashboard import bundle as ml_bundle
from floodplan.sim import NX, NY, Plan, simulate, REFERENCE, RockGrid, SWI, INJ, PRO

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'results'
BASE = Plan(300,.5)
PLANS = [Plan(r,s/100) for r in range(200,601,100) for s in range(20,81,10)]



def csvfile(name, records):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)


def compute():
    OUT.mkdir(exist_ok=True)
    models, summary, history = [], [], []
    rock = REFERENCE
    csvfile('grid.csv', [dict(**row, pore_volume_m3=rock.pv[i],
                               ky_over_kx=rock.ky[i]/rock.kx[i])
                         for i,row in enumerate(rock.records())])
    with (ROOT/'samples/rock.csv').open('w', newline='') as f:
        rows = list(rock.records())
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    sensitivity = []
    for directional in (False, True):
        for variable in (False, True):
            case = RockGrid(rock.kx, rock.ky if directional else rock.kx,
                            rock.phi if variable else .20)
            for rate in (300, 400):
                rows = simulate(Plan(rate,.5), rock=case)
                z = rows[-1]
                sensitivity.append(dict(rate=rate, north=.5, anisotropic=directional,
                    variable_phi=variable, pv_m3=case.pv.sum(), peak_bar=z['peak'],
                    oil_m3=z['oil'], water_m3=z['water'], recovery=z['rf'],
                    first_report_wc_above_1pct=next((r['day'] for r in rows[1:]
                                                     if r['wc']>.01), None)))
    csvfile('sensitivity.csv', sensitivity)
    for plan in PLANS:
        rows=simulate(plan)
        last=rows[-1]
        key=dict(rate=plan.rate,north=plan.north)
        summary.append(dict(**key,oil_m3=last['oil'],water_m3=last['water'],
            recovery_fraction=last['rf'],peak_bar=last['peak'],passes_350_bar=last['peak']<=350,
            discounted_margin_usd=value(rows),max_balance_error_m3=last['error'],
            max_flow_error_m3d=last['flow_error'],transport_steps=last['substeps']))
        clean=[]
        for row in rows:
            scalar={x:y for x,y in row.items() if x not in ('p','sw')}
            history.append(dict(**key,**scalar))
            clean.append(dict(**scalar,p=row['p'].round(3).tolist(),sw=row['sw'].round(5).tolist()))
        models.append(dict(**key,rows=clean))
    csvfile('plans.csv',summary)
    csvfile('history.csv',history)
    payload=dict(nx=NX,ny=NY,kx=rock.kx.tolist(),ky=rock.ky.tolist(),
                 phi=rock.phi.tolist(),pv=rock.pv.tolist(),ratio=(rock.ky/rock.kx).tolist(),
                 ooip=rock.pv.sum()*(1-SWI),sensitivity=sensitivity,wells=INJ+PRO,
                 base=PLANS.index(BASE),models=models)
    (OUT/'data.json').write_text(json.dumps(payload,separators=(',',':'),allow_nan=False))
    print(max((r for r in summary if r['passes_350_bar']),key=lambda r:r['discounted_margin_usd'],default='No feasible plan'))


def render():
    html=(ROOT/'template.html').read_text(encoding='utf-8')
    from floodplan.volve.study import bundle as field
    field_path=ROOT/'floodplan/volve'
    html=html.replace('__VOLVE_PANEL__',(field_path/'panel.html').read_text(encoding='utf-8'))
    html=html.replace('__VOLVE_JS__',(field_path/'panel.js').read_text(encoding='utf-8'))
    html=html.replace('__VOLVE_DATA__',json.dumps(field(),separators=(',',':'),allow_nan=False))
    from floodplan.opt.report import bundle as controls
    opt_path=ROOT/'floodplan/opt'
    html=html.replace('__OPT_PANEL__',(opt_path/'panel.html').read_text(encoding='utf-8'))
    html=html.replace('__OPT_JS__',(opt_path/'panel.js').read_text(encoding='utf-8'))
    html=html.replace('__CONTROL_DATA__',json.dumps(controls(),separators=(',',':'),allow_nan=False))
    ml_path=ROOT/'floodplan/surrogate'
    html=html.replace('__ML_PANEL__',(ml_path/'panel.html').read_text(encoding='utf-8'))
    html=html.replace('__ML_JS__',(ml_path/'panel.js').read_text(encoding='utf-8'))
    html=html.replace('__ML_DATA__',json.dumps(ml_bundle(),separators=(',',':'),allow_nan=False))
    html=html.replace('__PANEL__',(ROOT/'ensemble/panel.html').read_text(encoding='utf-8'))
    html=html.replace('__FORECAST_JS__',(ROOT/'ensemble/panel.js').read_text(encoding='utf-8'))
    html=html.replace('__ENSEMBLE__',json.dumps(uncertainty(),separators=(',',':'),allow_nan=False))
    html=html.replace('__BENCHMARK__',json.dumps(bundle(),separators=(',',':'),allow_nan=False))
    (ROOT/'FloodPlan.html').write_text(html.replace("__DIAGNOSTICS__",json.dumps(calculate(),allow_nan=False)).replace('__DATA__',(OUT/'data.json').read_text()),encoding='utf-8')


if __name__=='__main__':
    compute()
    render()
