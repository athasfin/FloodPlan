"""Predict a controlled Egg forecast from a rock ID with no simulator response."""
import argparse
from pathlib import Path
import numpy as np
from ensemble.run import CACHE, download, load_rock
from floodplan.surrogate.model import load, curves_from
from floodplan.surrogate.proxy import proxy
from .control import OUT, schedule, predict, cash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id",type=int,required=True,choices=range(100),metavar="0..99")
    parser.add_argument("--multipliers",type=float,nargs=3,default=np.loadtxt(OUT/"chosen.txt"))
    parser.add_argument("--out",type=Path,default=Path("private/control.csv"))
    args = parser.parse_args()
    rates = schedule(args.multipliers)
    CACHE.mkdir(parents=True,exist_ok=True)
    download("include/ACTIVE.INC","ACTIVE.INC")
    reduced = proxy(load_rock(args.id))["curves"]
    base = curves_from(load(),reduced[None])[:,:,0]
    oil = predict(base,np.loadtxt(OUT/"weights.csv",delimiter=","),args.multipliers)[0]
    values = cash(oil,args.multipliers)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    np.savetxt(args.out,np.column_stack([np.arange(1,121)*30,rates,oil,
               np.cumsum(240*rates)-oil,values]),delimiter=",",fmt="%.8f",
               comments="",header="day,rate_per_injector_rm3d,oil_rm3,water_rm3,npv_musd")
    print(f"Predicted project NPV {values[-1]:.3f} million USD")


if __name__=="__main__":
    main()
