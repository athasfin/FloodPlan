"""Hall and Chan diagnostics use end-of-interval dates and interval-average rates."""
import numpy as np
from . import vectors,axis,ratio


def hall(day,qi,bhp,pavg):
    t,q,b,p=vectors(day,qi,bhp,pavg)
    axis(t)
    if np.any(q<0):
        raise ValueError('Negative injection')
    if np.any((q[1:]>0)&(b[1:]<=p[1:])):
        raise ValueError("Active injection requires positive pressure differential")
    dt=np.diff(t)
    dv=q[1:]*dt
    dh=np.where(q[1:]>0,(b-p)[1:]*dt,0)
    return np.r_[0.,np.cumsum(dv)],np.r_[0.,np.cumsum(dh)],np.r_[np.nan,ratio(dh,dv)]


def chan(day,qo,qw):
    t,o,w=vectors(day,qo,qw)
    axis(t)
    if np.any(o<0) or np.any(w<0):
        raise ValueError('Negative production')
    wor=ratio(w,o)
    deriv=np.full_like(t,np.nan)
    ids=np.flatnonzero(np.isfinite(wor)&(t>0))
    for block in np.split(ids,np.where(np.diff(ids)>1)[0]+1):
        if len(block)>1:
            deriv[block]=np.gradient(wor[block],t[block])
    return wor,deriv
