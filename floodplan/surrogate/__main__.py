"""Predict from a published permeability ID or a local Egg PERM.INC."""
import argparse
from pathlib import Path
import numpy as np
from ensemble.run import CACHE, download, grid, load_rock
from .generate import DATES
from .model import LIQUID, predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--id",type=int,choices=range(100),metavar="0..99")
    src.add_argument("--perm",type=Path)
    parser.add_argument("--out",type=Path,default=Path("private/prediction"))
    args = parser.parse_args()
    CACHE.mkdir(parents=True,exist_ok=True)
    mask = download("include/ACTIVE.INC","ACTIVE.INC")
    rock = grid(mask,args.perm.read_bytes()) if args.perm else load_rock(args.id)
    curves,maps = predict(rock)
    args.out.mkdir(parents=True,exist_ok=True)
    step = np.arange(1,121)
    oil,pressure = curves.T
    np.savetxt(args.out/"forecast.csv",np.column_stack(
        [step*30,oil,LIQUID*step-oil,pressure]),fmt="%d,%.6f,%.6f,%.6f",
        header="day,oil_rm3,water_rm3,mean_pressure_bar",comments="")
    np.savez_compressed(args.out/"fields.npz",days=DATES,active=rock[0],
                        sw=maps[:,0],pressure_bar=maps[:,1])
    print(f"Day 3600 oil {oil[-1]:,.1f} rm³. Predictions saved in {args.out}")


if __name__=="__main__":
    main()
