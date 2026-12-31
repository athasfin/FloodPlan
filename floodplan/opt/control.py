"""Three-stage control surrogate and discrete lower-tail optimization."""
import itertools
import json
import numpy as np
from scipy.optimize import differential_evolution
from .experiment import OUT, BLOCKS, schedule, TRAIN, CAL, TEST

DISCOUNT = 1.10**(-np.arange(1,121)*30/365)
CAPITAL = 20e6
BASE = np.ones(3)


def cash(oil,u):
    """Cumulative discounted project cash flow in million USD."""
    liquid = 240*schedule(u)
    oil = np.asarray(oil,float)
    if oil.ndim not in (1,2) or oil.shape[-1]!=120 or not oil.size or not np.isfinite(oil).all():
        raise ValueError("Require 120 finite cumulative oil observations per trajectory")
    inc = np.diff(oil,axis=-1,prepend=0)
    return (np.cumsum((300*inc-9*liquid-12*(liquid-inc))*DISCOUNT,axis=-1)-CAPITAL)/1e6


def stats(npvs):
    a = np.asarray(npvs)
    if a.ndim!=1 or not len(a) or len(a)%5 or not np.isfinite(a).all():
        raise ValueError("Require complete equal-weight quintiles")
    mean,tail = a.mean(),np.sort(a)[:len(a)//5].mean()
    return np.array([mean,tail,.5*(mean+tail)])


def warp(base,u):
    """Sample a fixed-rate oil prediction at equivalent injected volume."""
    month = np.minimum(120,np.cumsum(schedule(u)/79.5))
    lo = month.astype(int)
    w = month-lo
    c = np.pad(base,((0,0),(1,0)))
    return c[:,lo]*(1-w)+c[:,np.minimum(lo+1,120)]*w


def basis(u):
    a,b,c = np.array(u)-1.
    return np.array([a,b,c,a*a,b*b,c*c,a*b,b*c,a*c])


def fit(base,random):
    """Use the 60 fitting IDs only. Zero correction at the original controls."""
    x,y = [],[]
    for i in TRAIN:
        u = random[i,1:4]
        x.append(basis(u))
        y.append(random[i,7:127]-warp(base[i:i+1],u)[0])
    x = np.stack(x)
    return np.linalg.solve(x.T@x+.02*np.eye(9),x.T@np.stack(y))


def predict(base,weights,u):
    oil = warp(base,u)+basis(u)@weights
    total = np.cumsum(240*schedule(u))
    # Project onto nondecreasing oil and water totals.
    water = np.maximum.accumulate(np.maximum(0,total-oil),axis=-1)
    return np.maximum.accumulate(np.maximum(0,total-water),axis=-1)


def candidates():
    return [np.array(x)/20 for x in itertools.product(range(13,25),repeat=3)
            if np.dot(x,BLOCKS)<=2400]


def optimize(base,weights):
    def score(u):
        return stats(cash(predict(base,weights,u),u)[:,-1])
    def loss(x):
        return -score(x/20)[2] if x@BLOCKS<=2400 else 1e3
    trace=[]
    res = differential_evolution(loss,[(13,24)]*3,integrality=True,seed=606,
                                 tol=1e-8,popsize=10,maxiter=70,polish=False,
                                 callback=lambda x,convergence:trace.append(-loss(x)))
    rows = np.array([np.r_[u,score(u)] for u in candidates()])
    best = rows[rows[:,-1].argmax()]
    if -res.fun > best[-1]+1e-8:
        raise ArithmeticError("Inconsistent optimizer")
    return best[:3],rows,dict(de=(res.x/20).tolist(),de_score=-res.fun,trace=trace)


def band(truth,model,u):
    """90% simultaneous path bands for oil and discounted cash, per schedule."""
    e = np.abs(truth-model).max(1)/1000
    ids = np.r_[CAL,TEST]
    d = np.full_like(e,np.nan,dtype=float)
    d[ids] = np.abs(cash(truth[ids],u)-cash(model[ids],u)).max(1)/.3
    scores = np.maximum(e,d)
    rank = int(np.ceil(.90*(len(CAL)+1)))
    q = np.sort(scores[CAL])[rank-1]
    return dict(oil_half_width=1000*q,npv_half_width=.3*q,
                paths=int(sum(scores[TEST]<=q)),
                oil_endpoint=int(sum(abs(truth[TEST,-1]-model[TEST,-1])<=1000*q)),
                npv_endpoint=int(sum(abs(cash(truth[TEST],u)[:,-1]-cash(model[TEST],u)[:,-1])<=.3*q)))


def load_data(name,ids):
    a = np.loadtxt(OUT/(name+".csv"),delimiter=",",skiprows=1,ndmin=2)
    if a.shape!=(len(ids),247) or not np.isfinite(a).all() or set(a[:,0])!=set(ids):
        raise ValueError("Incomplete run")
    if a[:,4:6].min()<0 or a[:,4:6].max()>=1e-5 or np.diff(a[:,7:].reshape(-1,120),axis=1,prepend=0).min() < -1e-5:
        raise ValueError("Simulator residuals or volumes")
    for row in a:
        np.testing.assert_allclose(row[7:127]+row[127:],np.cumsum(240*schedule(row[1:4])),rtol=0,atol=2e-5)
    return a[np.argsort(a[:,0])]


def solve():
    base = np.loadtxt(OUT/"baseline_ml.csv",delimiter=",")
    a = load_data("random",range(100))
    weights = fit(base,a)
    u,rows,meta = optimize(base[TRAIN],weights)
    np.savetxt(OUT/"chosen.txt",u,fmt="%.2f")
    np.savetxt(OUT/"ranking.csv",rows,delimiter=",",fmt="%.9f",comments="",
               header="early,middle,late,mean_musd,tail_musd,score_musd")
    np.savetxt(OUT/"weights.csv",weights,delimiter=",")
    (OUT/"search.json").write_text(json.dumps(meta))
    print(u,len(rows),meta)


if __name__=="__main__":
    solve()
