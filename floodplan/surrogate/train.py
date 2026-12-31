"""Train from paired runs, calibrate without test labels and score frozen predictions."""
import base64
import csv
import json
import math
from hashlib import sha256
import numpy as np

from ensemble.forecast import read
from ensemble.run import CACHE, MASK
from .generate import PRIVATE, TRAIN, CAL, TEST, DATES
from .model import (OUT, LIQUID, PV, N, MONTH, select, curve_fit, fit_fields,
                    correct, load)


def write(name, obj):
    (OUT/name).write_text(json.dumps(obj,separators=(",",":"),allow_nan=False)+"\n")


def table(name, rows):
    with (OUT/name).open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def dataset(mode,ids):
    curves, fields = [], []
    for idx in ids:
        with np.load(PRIVATE/f"{mode}{idx:02}.npz",allow_pickle=False) as f:
            if int(f["index"])!=idx:
                raise ValueError("Snapshot ID mismatch")
            curves.append(f["curves"])
            fields.append(f["fields"])
    c,a = np.stack(curves),np.stack(fields).astype(float)
    if (c.shape!=(len(ids),120,2) or a.shape!=(len(ids),4,2,N)
            or not np.isfinite(a).all() or not np.isfinite(c).all()):
        raise ValueError("Incomplete snapshot")
    np.testing.assert_allclose(a[:,:,1].mean(-1),c[:,MONTH,1],rtol=0,atol=.0001)
    np.testing.assert_allclose((a[:,:,0]-.1).sum(-1)*PV,c[:,MONTH,0],rtol=0,atol=.05)
    if mode=="reference":
        archived = read(list(range(100)), "case")[0][ids][:,:,[1,4]]
        np.testing.assert_allclose(archived,c,rtol=0,atol=1.1e-5)
        c = archived
    return c,a


def arrival(oil):
    wc = 1-np.diff(oil,prepend=0,axis=1)/LIQUID
    if not np.all((wc>.01).any(1)):
        raise ValueError("Censored breakthrough")
    return 30*(1+(wc>.01).argmax(1))


def metrics(y, pred, fields, maps):
    d = abs(y-pred)
    f = abs(fields-maps)
    return dict(oil_mae_rm3=d[:,:,0].mean(), final_mae_rm3=d[:,-1,0].mean(),
                final_mape_pct=100*(d[:,-1,0]/y[:,-1,0]).mean(),
                worst_final_pct=100*(d[:,-1,0]/y[:,-1,0]).max(),
                final_r2=1-(d[:,-1,0]**2).sum()/np.var(y[:,-1,0])/len(y),
                pressure_mae_bar=d[:,:,1].mean(),
                breakthrough_mae_days=abs(arrival(y[:,:,0])-arrival(pred[:,:,0])).mean(),
                sw_mae=f[:,:,0].mean(),cell_pressure_mae_bar=f[:,:,1].mean(),
                sw_p95=np.quantile(f[:,:,0],.95),cell_pressure_p95_bar=np.quantile(f[:,:,1],.95))


def radius(y, pred):
    """Split conformal endpoint radius at 90% nominal marginal coverage."""
    e = np.sort(abs(y-pred))
    return float(e[math.ceil(.9*(len(e)+1))-1])


def paired_maps(mask, a, b):
    # UI only. Use a common 8-bit display scale and 255 for inactive cells.
    c = np.zeros((2,7,60,60))
    c[:,mask] = [a,b]
    layer = c[:,3]
    lo,hi = layer[:,mask[3]].min(),layer[:,mask[3]].max()
    view = np.round(254*(layer-lo)/(hi-lo)).clip(0,254).astype("u1")
    view[:,~mask[3]]=255
    return [round(lo,4),round(hi,4),base64.b64encode(view.tobytes()).decode()]


def fitted(model, ids, z):
    x,a = dataset("proxy",ids)
    pred, maps = zip(*(correct(model,c,m,z) for c,m in zip(x,a)))
    return np.stack(pred),np.stack(maps)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    raw = (CACHE/"ACTIVE.INC").read_bytes()
    if sha256(b" ".join(raw.split())).hexdigest()!=MASK:
        raise ValueError("Mask checksum mismatch")
    active = np.array(raw.split()[1:-1],int).reshape(7,60,60).astype(bool)
    z = np.nonzero(active)[0]/3-1.
    split = {label:list(map(int,ids)) for label,ids in
             [("fit",TRAIN),("calibration",CAL),("test",TEST)]}
    write("split.json",split)
    x,a = dataset("proxy",TRAIN)
    y,b = dataset("reference",TRAIN)
    alpha,loss = select(x,y)
    model = curve_fit(x,y,alpha)
    model["heads"] = fit_fields(a,b,z)
    write("weights.json",{k:v.tolist() for k,v in model.items()})
    model = load()
    calibrated,_ = fitted(model,CAL,z)
    cal_ref,_ = dataset("reference",CAL)
    width = radius(cal_ref[:,-1,0],calibrated[:,-1,0])
    table("calibration.csv",[dict(id=idx,oil_ref=r[-1,0],oil_ml=p[-1,0])
                             for idx,r,p in zip(CAL,cal_ref,calibrated)])
    # No model fitting or calibration after this line.
    pred,maps = fitted(model,TEST,z)
    coarse,raw_maps = dataset("proxy",TEST)
    target,ref = dataset("reference",TEST)
    base = metrics(target,np.broadcast_to(y.mean(0),target.shape),ref,b.mean(0))
    results = dict(alpha=alpha,cv_loss=loss,train_mean=base,
                   proxy=metrics(target,coarse,ref,raw_maps),
                   surrogate=metrics(target,pred,ref,maps),
                   interval_half_width_rm3=width,
                   covered=int((abs(pred[:,-1,0]-target[:,-1,0])<=width).sum()),
                   storage_max_rm3=abs((maps[:,:,0]-.1).sum(-1)*PV-pred[:,MONTH,0]).max(),
                   min_sw=maps[:,:,0].min(),max_sw=maps[:,:,0].max())
    if results["storage_max_rm3"]>=1e-5 or maps[:,:,0].min()<.1-1e-8 or maps[:,:,0].max()>.9000001:
        raise ArithmeticError("Invalid forecast")
    print(json.dumps(results,indent=2))
    write("scores.json",results)
    records, spatial, views = [], [], {}
    for i,idx in enumerate(TEST):
        for t,(r,c,p) in enumerate(zip(target[i],coarse[i],pred[i])):
            records.append(dict(id=idx,day=(t+1)*30,oil_ref=r[0],oil_proxy=c[0],oil_ml=p[0],
                                bar_ref=r[1],bar_proxy=c[1],bar_ml=p[1],
                                water_ml=(t+1)*LIQUID-p[0]))
        views[str(idx)]=[]
        for k,day in enumerate(DATES):
            row = dict(id=idx,day=day)
            pair = []
            for j,name in enumerate(["sw","bar"]):
                r,p = ref[i,k,j],maps[i,k,j]
                row[name+"_mae"]=abs(p-r).mean()
                row[name+"_proxy_mae"]=abs(raw_maps[i,k,j]-r).mean()
                pair.append(paired_maps(active,r,p))
            spatial.append(row)
            views[str(idx)].append(pair)
    table("holdout.csv",records)
    table("spatial.csv",spatial)
    write("layer4.json",views)


if __name__=="__main__":
    main()
