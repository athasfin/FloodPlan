"""Multi-output residual ridge for curves and shared nonlinear regressions for maps."""
from pathlib import Path
import json
import numpy as np
from floodplan.sim.egg import PV, RATE
from .generate import DATES

OUT = Path(__file__).resolve().parents[2]/"results/surrogate"
LIQUID = 8*RATE*30
MONTH = np.array(DATES)//30 - 1
N = 18553


def features(curves):
    """Samples of the reduced-model history. No reference response as input."""
    oil, pressure = curves.transpose(2,0,1)
    increments = np.diff(oil,prepend=0,axis=1)
    return np.column_stack((oil[:,1::3]/10000, increments[:,1::3]/2000,
                            pressure[:,1::3]/2))


def curve_fit(x, y, alpha):
    f = features(x)
    center = f.mean(0)
    f -= center
    residual = (y-x).reshape(len(x),-1)
    offset = residual.mean(0)
    coefficients = f.T @ np.linalg.solve(f@f.T+alpha*np.eye(len(x)),residual-offset)
    return dict(center=center, offset=offset, weights=coefficients)


def curves_from(model, x):
    r = (features(x)-model["center"]) @ model["weights"]+model["offset"]
    pred = x + r.reshape(x.shape)
    # No withdrawal beyond injected volume, no decrease of cumulative liquids.
    oil = pred[:,:,0]
    for k in range(120):
        last = 0 if not k else oil[:,k-1]
        oil[:,k] = np.clip(oil[:,k],last,last+LIQUID)
    return pred


def select(x,y):
    """Five folds inside the fitting group, each containing complete models."""
    costs = {}
    for alpha in (.01,.1,1.,10.,100.,1000.):
        loss = []
        for val in np.array_split(np.arange(len(x)),5):
            tr = np.setdiff1d(np.arange(len(x)),val)
            model = curve_fit(x[tr],y[tr],alpha)
            e = abs(curves_from(model,x[val])-y[val])
            loss.append(e[:,:,0].mean()/1000 + e[:,-1,0].mean()/1000 + e[:,:,1].mean()/.1)
        costs[alpha] = float(np.mean(loss))
    return min(costs,key=costs.get), costs


def local_basis(maps, k, z):
    s,p = maps[:,0], maps[:,1]
    a = s[k]
    u = (p[k]-p[k].mean())*.25
    b = s[max(k-1,0)]
    c = s[min(k+1,3)]
    return np.column_stack([np.ones(N),z,a,a*a,a**3,u,u*u,u*a,z*a,z*u,
                            b,c,b*b,c*c,b*c,b*a,c*a,
                            *[np.maximum(0,a-knot) for knot in (.2,.3,.4,.5,.6,.7,.8)],
                            *((p-p.mean(1,keepdims=True))*.25)])


def fit_fields(x, y, z):
    """Accumulate small normal equations in blocks, one pair of heads per date."""
    heads = []
    for k in range(4):
        gram, rhs = 0.,0.
        for proxy, ref in zip(x,y):
            f = local_basis(proxy,k,z)
            gram += f.T@f
            rhs += f.T@(ref[k]-proxy[k]).T
        heads.append(np.linalg.solve(gram+.1*np.eye(len(gram)),rhs))
    return np.stack(heads)


def correct(model, curves, fields, z):
    if (curves.shape != (120,2) or fields.shape != (4,2,N) or z.shape != (N,)
            or not all(np.isfinite(x).all() for x in (curves,fields,z))):
        raise ValueError("Expected complete reduced Egg curves and four active-cell maps")
    forecast = curves_from(model,curves[None])[0]
    maps = fields.astype(float,copy=True)
    for k, t in enumerate(MONTH):
        maps[k] += (local_basis(fields,k,z)@model["heads"][k]).T
        sw,p = maps[k]
        p += forecast[t,1]-p.mean()
        # Enforce the global displacement constraint while keeping saturation bounded.
        np.clip(sw,.1,.9,out=sw)
        delta = forecast[t,0]/PV - (sw-.1).sum()
        room = .9-sw if delta>=0 else sw-.1
        if abs(delta) > room.sum()+1e-9:
            raise ArithmeticError("Infeasible storage")
        sw += room*(delta/max(room.sum(),1.e-12))
    return forecast,maps


def load(path=OUT/"weights.json"):
    return {k:np.asarray(v,float) for k,v in json.loads(path.read_text()).items()}


def predict(rock, model=None):
    """Run from permeability alone. Input follows ensemble.run.grid."""
    from .proxy import proxy
    reduced = proxy(rock)
    z = np.nonzero(rock[0])[0]/3-1.
    return correct(load() if model is None else model, reduced["curves"], reduced["fields"],z)
