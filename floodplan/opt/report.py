"""Score the locked schedule against independent full-simulator outcomes."""
import json
import numpy as np
from ensemble.forecast import read
from .control import OUT, BASE, TRAIN, CAL, TEST, band, load_data, cash, predict, stats, warp
from .experiment import design, schedule


def evaluate():
    base = np.loadtxt(OUT/"baseline_ml.csv",delimiter=",")
    w = np.loadtxt(OUT/"weights.csv",delimiter=",")
    u = np.loadtxt(OUT/"chosen.txt")
    baseline = read(list(range(100)),"case")[0][:,:,1]
    random = load_data("random",range(100))
    np.testing.assert_allclose(random[:,1:4],design(),atol=1e-10,rtol=0)
    ids = np.sort(np.r_[CAL,TEST])
    runs = load_data("chosen",ids)
    np.testing.assert_allclose(runs[:,1:4],np.tile(u,(len(ids),1)))
    y = np.full_like(base,np.nan)
    y[ids] = runs[:,7:127]
    p = predict(base,w,u)
    out = dict(u=u.tolist(),baseline_band=band(baseline,base,BASE),chosen_band=band(y,p,u),
               max_balance=float(max(random[:,4].max(),runs[:,4].max())),
               max_residual=float(max(random[:,5].max(),runs[:,5].max())),
               max_report_bhp=float(runs[:,6].max()),
               injected_rm3=float(240*schedule(u).sum()))
    rows = {}
    for label,t,m,controls in [("base",baseline,base,BASE),("chosen",y,p,u)]:
        ml = cash(m,controls)
        ref = np.full_like(ml,np.nan)
        ref[TEST] = cash(t[TEST],controls)
        out[label] = dict(test=stats(ref[TEST,-1]).tolist(),pred=stats(ml[TEST,-1]).tolist(),
                          train_pred=stats(ml[TRAIN,-1]).tolist(),
                          oil_mae=float(abs(t[TEST,-1]-m[TEST,-1]).mean()),
                          npv_mae=float(abs(ref[TEST,-1]-ml[TEST,-1]).mean()),
                          mean_oil=float(t[TEST,-1].mean()))
        for i in TEST:
            rows.setdefault(str(i),{})[label] = np.stack([ref[i],ml[i]]).round(6).tolist()
    before = cash(baseline[TEST],BASE)[:,-1]
    after = cash(y[TEST],u)[:,-1]
    gains = after-before
    idx = np.random.default_rng(606).integers(0,len(TEST),size=(10000,len(TEST)))
    def objective(a):
        return .5*(a.mean(1)+np.sort(a,axis=1)[:,:4].mean(1))
    out.update(wins=int(sum(gains>0)),worst=float(gains.min()),
               gain_ci=np.quantile(objective(after[idx])-objective(before[idx]),[.025,.975]).tolist())
    for kind in ("static","warp","ml"):
        errors = []
        for i in TEST:
            ctrl = random[i,1:4]
            model = {"static":base[i],"warp":warp(base[i:i+1],ctrl)[0],
                     "ml":predict(base[i:i+1],w,ctrl)[0]}[kind]
            target = random[i,7:127]
            errors.append([abs(model-target).mean(),abs(model[-1]-target[-1]),
                           abs(cash(target,ctrl)[-1]-cash(model,ctrl)[-1])])
        out[kind+"_random_mae"] = np.mean(errors,axis=0).tolist()
    return out,rows


def bundle():
    from .neighbors import compare
    summary,rows = evaluate()
    ranking = np.loadtxt(OUT/"ranking.csv",delimiter=",",skiprows=1)
    return dict(neighbors=compare(),results=summary,paths=rows,ranking=ranking.round(7).tolist())


if __name__=="__main__":
    s = json.dumps(evaluate()[0],indent=2,allow_nan=False)
    print(s)
    (OUT/"report.json").write_text(s+"\n")
