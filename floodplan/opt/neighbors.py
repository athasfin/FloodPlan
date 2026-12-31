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
