"""Full simulator experiments, with rates per injector at 30-day resolution."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from ensemble.run import CACHE, download, load_rock
from floodplan.sim.egg import Egg, RATE
from floodplan.surrogate.generate import TRAIN, CAL, TEST

OUT = Path(__file__).resolve().parents[2]/"results/control"
BLOCKS = [24,36,60]


def schedule(u):
    u = np.asarray(u,float)
    if u.shape != (3,) or not np.all((u>=.65)&(u<=1.2)) or u@BLOCKS>120.000001:
        raise ValueError("Rate or total volume limit")
    return RATE*np.repeat(u,BLOCKS)


def design():
    rng = np.random.default_rng(606)
    samples = []
    while len(samples)<100:
        u = rng.uniform(.65,1.2,3)
        if u@BLOCKS<=120:
            samples.append(u)
    return np.array(samples)


def run(idx,mode):
    u = design()[idx] if mode=="random" else np.loadtxt(OUT/"chosen.txt")
    h,b,r = Egg(grid=load_rock(idx)).simulate(rates=schedule(u))
    if max(b,r)>=1e-5 or not np.isfinite(h).all():
        raise ValueError((idx,b,r))
    out = np.r_[idx,u,b,r,h[:,8:16].max(),h[:,1],h[:,2]]
    np.savetxt(CACHE/f"{mode}{idx:02}.txt",out[None],fmt="%.12g",delimiter=",")
    print(idx,u,b,r,flush=True)


if __name__=="__main__":
    mode, batch = sys.argv[1],int(sys.argv[2])
    CACHE.mkdir(parents=True,exist_ok=True)
    download("include/ACTIVE.INC","ACTIVE.INC")
    ids = np.arange(100) if mode=="random" else np.r_[CAL,TEST]
    with ProcessPoolExecutor(3) as pool:
        for job in [pool.submit(run,int(i),mode) for i in np.array_split(ids,20)[batch]]:
            job.result()
