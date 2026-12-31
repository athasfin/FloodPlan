"""Check every one-step feasible neighbor of the locked Week 6 solution."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from ensemble.run import CACHE, download, load_rock
from floodplan.sim.egg import Egg
from .experiment import schedule, TEST
from .control import cash

NEIGHBORS = [(1.15,.65,.65),(1.2,.70,.65),(1.2,.65,.70)]


def solve(i,u):
    rock = load_rock(i)
    h,b,r = Egg(grid=rock).simulate(rates=schedule(u))
    if not np.isfinite(h).all() or max(b,r)>=1e-5:
        raise ArithmeticError("Neighbor balance check")
    return [i,*u,b,r,h[-1,1],h[-1,2],cash(h[:,1],u)[-1]]


if __name__=="__main__":
    i = int(TEST[int(sys.argv[1])])
    CACHE.mkdir(parents=True,exist_ok=True)
    download("include/ACTIVE.INC","ACTIVE.INC")
    load_rock(i)
    with ProcessPoolExecutor(3) as pool:
        rows = [j.result() for j in [pool.submit(solve,i,u) for u in NEIGHBORS]]
    np.savetxt(CACHE/f"neighbor{i:02}.txt",rows,delimiter=",",fmt="%.14g")


def compare():
    """Pair on ID before comparing the locked policy with every axial neighbor."""
    from .control import CAL, OUT, load_data, stats
    ids = np.sort(np.r_[CAL,TEST])
    chosen = load_data("chosen",ids)[np.isin(ids,TEST)]
    u = np.loadtxt(OUT/"chosen.txt")
    ref = cash(chosen[:,7:127],u)[:,-1]
    data = np.loadtxt(OUT/"neighbors.csv",delimiter=",",skiprows=1)
    if (data.shape!=(len(TEST)*3,9) or not np.isfinite(data).all()
            or data[:,4:6].max()>=1e-5 or data[:,4:8].min()<0):
        raise ValueError("Invalid neighborhood runs")
    rows = []
    for controls in NEIGHBORS:
        a = data[(data[:,1:4]==controls).all(1)]
        a = a[a[:,0].argsort()]
        np.testing.assert_array_equal(a[:,0],chosen[:,0])
        np.testing.assert_allclose(a[:,6]+a[:,7],240*schedule(controls).sum(),rtol=0,atol=1e-5)
        rows.append([*controls,*stats(a[:,8]),int(sum(ref>a[:,8]))])
    return sorted(rows,key=lambda r:-r[5])
