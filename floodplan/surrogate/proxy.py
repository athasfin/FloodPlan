"""Low-cost fixed-control Egg proxy. Compile once with python -m floodplan.surrogate.proxy."""
from ctypes import CDLL, c_int
from functools import lru_cache
from pathlib import Path
import os
import subprocess
import sys

import numpy as np
from numpy.ctypeslib import ndpointer

from floodplan.sim.egg import Egg, PV, phases
from .generate import DATES

LIB = Path(__file__).with_name("transport.dll" if sys.platform=="win32" else "transport.so")
REFRESH = [0,180,360,540,720,900,1260,1800,2400,3000,3600]


@lru_cache(maxsize=1)
def kernel():
    fn = CDLL(str(LIB)).advance
    ints = ndpointer(np.int32, ndim=1, flags="C_CONTIGUOUS")
    nums = ndpointer(np.float64, ndim=1, flags="C_CONTIGUOUS")
    fn.argtypes = [c_int,c_int,ints,ints,ints,nums,nums,nums,nums,nums,nums]
    fn.restype = c_int
    return fn


def proxy(rock):
    model = Egg(grid=rock)
    n = model.n
    sw = np.full(n,.1)
    w,o = phases(np.linspace(.1,.9,257))
    fw = w/(w+o)
    oil = np.empty(120)
    pmean, frames = [], []
    scale = 15/PV
    for pos,day in enumerate(REFRESH):
        q,qi,qp,_ = model.pressure(sw)
        p = 395 + model.u[:n] + .08825985*model.depth
        pmean.append(p.mean())
        if day in DATES:
            frames.append(np.stack([sw,p]))
        if day==3600:
            break
        src = np.where(q>=0,model.i,model.j)
        dst = np.where(q>=0,model.j,model.i)
        sort = np.argsort(dst,kind="stable")
        offsets = np.r_[0,np.cumsum(np.bincount(dst,minlength=n))].astype(np.int32)
        weights = np.abs(q)*scale
        out = np.bincount(src,weights,minlength=n)
        out[model.produce] += qp*scale
        inj = np.zeros(n)
        inj[model.inject] = qi*scale
        order = np.argsort(-model.u[:n]).astype(np.int32)
        block = oil[day//30:REFRESH[pos+1]//30]
        status = kernel()(n,len(block),order,offsets,src[sort].astype(np.int32),
                          weights[sort],out,inj,fw,sw,block)
        if status or not np.isfinite(sw).all() or sw.min()<.099999 or sw.max()>.900001:
            raise ArithmeticError("Implicit proxy transport failed")
    pressure = np.interp(np.arange(30,3601,30),REFRESH,pmean)
    return dict(fields=np.stack(frames),curves=np.column_stack([oil*PV,pressure]))


if __name__ == "__main__":
    subprocess.run([os.getenv("CXX","g++"),"-std=c++17","-O3","-shared","-fPIC",
                    str(LIB.with_suffix(".cpp")),"-o",str(LIB)],check=True)
