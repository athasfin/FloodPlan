"""Build paired field snapshots. No raw source grids in the outputs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter

import numpy as np

from ensemble.run import CACHE, download, load_rock
from floodplan.sim.egg import Egg

PRIVATE = Path("private/ml")
DATES = (360, 900, 1800, 3600)
IDS = np.random.default_rng(501).permutation(100)
TRAIN, CAL, TEST = np.split(IDS, [60,80])


def run(idx, mode):
    rock = load_rock(idx)
    start = perf_counter()
    if mode == "reference":
        frames = []
        def observe(day, sw, p):
            if day in DATES:
                frames.append(np.stack([sw, p]))
        history, balance, residual = Egg(grid=rock).simulate(observe=observe)
        elapsed = perf_counter()-start
        if max(balance,residual) >= 1e-5:
            raise ArithmeticError("Unbalanced reference")
        data = dict(fields=np.stack(frames), curves=history[:,[1,7]])
    else:
        from .proxy import proxy
        data = proxy(rock)
        elapsed = perf_counter()-start
    np.savez_compressed(PRIVATE/f"{mode}{idx:02}.npz", index=idx, seconds=elapsed,
                        **{k:v.astype(np.float32) if k=="fields" else v for k,v in data.items()})
    print(mode, idx, elapsed, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["reference","proxy"])
    p.add_argument("--ids",type=int,nargs="+",default=list(range(100)))
    p.add_argument("--workers",type=int,default=1)
    args = p.parse_args()
    PRIVATE.mkdir(parents=True,exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    download("include/ACTIVE.INC","ACTIVE.INC")
    with ProcessPoolExecutor(args.workers) as pool:
        jobs=[pool.submit(run,i,args.mode) for i in args.ids]
        for job in jobs:
            job.result()
