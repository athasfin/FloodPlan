"""Single process paired timing. Excludes setup, model loading and disk I/O."""
import json
from time import perf_counter
import numpy as np
from ensemble.run import CACHE, download, load_rock
from floodplan.sim.egg import Egg
from .generate import TEST
from .model import load, correct, OUT
from .proxy import proxy, kernel


def measure(idx):
    rock = load_rock(idx)
    model = load()
    kernel()
    start = perf_counter()
    full, _, _ = Egg(grid=rock).simulate()
    reference_s = perf_counter()-start
    trials, ml = [], []
    for _ in range(3):
        start = perf_counter()
        coarse = proxy(rock)
        z = np.nonzero(rock[0])[0]/3-1.
        middle = perf_counter()
        curves, _ = correct(model,coarse["curves"],coarse["fields"],z)
        end = perf_counter()
        trials.append(end-start)
        ml.append(end-middle)
    rows = np.genfromtxt(OUT/"holdout.csv",delimiter=",",names=True)
    subset = rows[rows["id"]==idx]
    np.testing.assert_allclose(full[:,1],subset["oil_ref"],rtol=0,atol=.0001)
    np.testing.assert_allclose(curves[:,0],subset["oil_ml"],rtol=0,atol=.01)
    np.testing.assert_allclose(curves[:,1],subset["bar_ml"],rtol=0,atol=.0001)
    return dict(id=int(idx),full_s=reference_s,hybrid_s=trials,correction_s=ml)


if __name__=="__main__":
    import sys
    CACHE.mkdir(parents=True,exist_ok=True)
    download("include/ACTIVE.INC","ACTIVE.INC")
    print("TIMING "+json.dumps(measure(TEST[int(sys.argv[1])])))
