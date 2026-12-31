"""Retrospective monitoring and expanding-window forecasts of recorded rates."""
import calendar
import csv
import json
import numpy as np
from .importer import OUT, save, VARS
from floodplan.mbe.diagnostics import chan


def read(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def history():
    data=read("well_months.csv")
    external=read("directorate.csv")
    if len(external)!=104 or len(data)!=526:
        raise ValueError("Missing records")
    field=[]
    for i,record in enumerate(external):
        y,m=divmod(2008*12+1+i,12)
        key=f"{y}-{m+1:02}"
        if record["month"]!=key:
            raise ValueError("Missing or repeated date")
        group=[r for r in data if r["month"]==key]
        def volume(name,well=None):
            v=[float(r[name]) for r in group if r[name] and (not well or r["well"]==well)]
            return round(sum(v),6) if v else None
        oil,gas,water,inj=[volume(k) for k in VARS]
        days=calendar.monthrange(y,m+1)[1]
        field.append(dict(month=key,days=days,oil=oil,gas=gas,water=water,injected=inj,
                          f4=volume("injected","15/9-F-4"),f5=volume("injected","15/9-F-5"),
                          water_cut=water/(water+oil) if oil+water else None,
                          surface_ratio=inj/(oil+water) if oil+water and inj is not None else None,
                          nod_oil=int(record["oil"]),nod_gas=int(record["gas"])))
    days=np.array([r["days"] for r in field])
    wor,gradient=chan(days.cumsum()-days[0],np.array([r["oil"] for r in field])/days,
                      np.array([r["water"] for r in field])/days)
    for r,v,d in zip(field,wor,gradient):
        r.update(wor=float(v) if np.isfinite(v) else None,
                 wor_change_per_day=float(d) if np.isfinite(d) else None)
    return field


def predict(past,include_injection):
    # Lagged calendar rates only. Fit a separate head for each of three outputs.
    cols=3 if include_injection else 2
    x=np.column_stack([past[3-k:len(past)+1-k,:cols] for k in (1,2,3)])
    fit=x[:-1]
    x=(x-fit.mean(0))/np.maximum(fit.std(0),1e-9)
    y=past[3:]
    coef=np.linalg.solve(x[:-1].T@x[:-1]+10*np.eye(x.shape[1]),x[:-1].T@(y-y.mean(0)))
    return np.maximum(0,y.mean(0)+x[-1]@coef)


def backtest(rows):
    # April 2008 to August 2016, omitting startup and final partial month.
    a=np.array([[r[k]/r["days"] for k in ("oil","water","injected")] for r in rows[2:-1]])
    if not np.isfinite(a).all():
        raise ValueError("Missing rates")
    forecasts=[]
    for t in range(36,len(a)):
        p=predict(a[:t],True)
        without=predict(a[:t],False)
        for j,name in enumerate(("oil","water","injected")):
            forecasts.append(dict(month=rows[t+2]["month"],stream=name,observed=a[t,j],
                persistence=a[t-1,j],ridge=p[j],production_only=without[j]))
    return forecasts


def analyze():
    field=history()
    forecasts=backtest(field)
    total={k:round(sum(r[k] for r in field if r[k] is not None),6)
           for k in (*VARS,"f4","f5","nod_oil","nod_gas")}
    scores={}
    for key in ("oil","water","injected"):
        f=[r for r in forecasts if r["stream"]==key]
        scores[key]={m:float(np.mean([abs(r["observed"]-r[m]) for r in f]))
                     for m in ("persistence","ridge","production_only")}
    diff={k:np.array([r[k]-r["nod_"+k] for r in field]) for k in ("oil","gas")}
    audit={k:dict(gap_pct=float(100*d.sum()/total["nod_"+k]),
                  monthly_mae=float(abs(d).mean()),largest=field[abs(d).argmax()]["month"],
                  max_abs=float(abs(d).max())) for k,d in diff.items()}
    return field,forecasts,dict(total=total,external=audit,mae=scores,months=len(forecasts)//3)


def bundle():
    field,_,s=analyze()
    return dict(rows=field,summary=s)


if __name__=="__main__":
    field,forecasts,s=analyze()
    save(OUT/"field.csv",field)
    save(OUT/"forecasts.csv",forecasts)
    text=json.dumps(s,indent=2,allow_nan=False)
    print(text)
    (OUT/"summary.json").write_text(text+"\n")
