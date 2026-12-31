"""Welge construction and explicit 1D reference transport experiment."""
import numpy as np
from scipy.optimize import minimize_scalar
from . import SWI,SOR,fluid


def welge(pore_volume,rate):
    if not np.isfinite([rate,pore_volume]).all() or min(rate,pore_volume)<=0:
        raise ValueError('Positive PV and injection rate required')
    def negative(s):
        return -fluid(s)[1]/(s-SWI)
    fit=minimize_scalar(negative,method='bounded',bounds=(SWI+1e-10,1-SOR),
                        options={'xatol':1e-13})
    if not fit.success:
        raise ArithmeticError(fit.message)
    slope=-fit.fun
    return dict(shock_sw=fit.x,shock_fw=fluid(fit.x)[1],slope=slope,
                mean_sw_bt=SWI+1/slope,pvi_bt=1/slope,days_bt=pore_volume/rate/slope)


def numerical_breakthrough(cells):
    # Constant flux, uniform line, injected fractional flow 1. Time unit = PVI.
    if cells<3:
        raise ValueError('At least 3 cells')
    sw=np.full(cells,SWI)
    target=welge(1,1)['shock_sw']
    threshold=.5*(target+SWI)
    dt=.18/cells
    injected=produced=0.
    for _ in range(10*cells):
        f=fluid(sw)[1]
        sw+=dt*cells*(np.r_[1.,f[:-1]]-f)
        produced+=dt*f[-1]
        injected+=dt
        if sw[-1]>=threshold:
            return injected,injected-produced-(sw-SWI).mean()
    raise ArithmeticError('No front arrival')
