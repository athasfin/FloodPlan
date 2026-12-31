"""Assemble controlled cases or regenerate fixed-schedule ML inputs."""
import sys
from pathlib import Path
import numpy as np
from .experiment import OUT, CAL, TEST
from floodplan.surrogate.model import curves_from, load


def assemble(name,folder):
    if name=="baseline":
        x = np.stack([np.load(folder/f"proxy{i:02}.npz")["curves"] for i in range(100)])
        np.savetxt(OUT/"baseline_ml.csv",curves_from(load(),x)[:,:,0],delimiter=",",fmt="%.7f")
        return
    if name not in ("random","chosen"):
        raise ValueError("Expected random, chosen or baseline")
    ids = range(100) if name=="random" else sorted(np.r_[CAL,TEST])
    lines = [(folder/f"{name}{i:02}.txt").read_text().strip() for i in ids]
    header = "id,early,middle,late,balance_rm3,residual_rm3d,report_bhp_bar,"+",".join(
        f"{v}_{d}" for v in ("oil","water") for d in range(30,3601,30))
    (OUT/f"{name}.csv").write_text("\n".join([header,*lines])+"\n")


if __name__=="__main__":
    assemble(sys.argv[1],Path(sys.argv[2]))
