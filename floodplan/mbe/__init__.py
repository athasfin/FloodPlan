"""Tank material balance. All pressures in bar, dates in days, volumes in m³.
We is reservoir volume. Oil and gas inventories and production are at surface.
"""
from dataclasses import dataclass
import numpy as np


def vectors(*cols):
    a=np.asarray(cols,dtype=float)
    if a.ndim!=2 or a.shape[1]<2 or not np.isfinite(a).all():
        raise ValueError('Expected equal-length finite 1D series')
    return a


def axis(t):
    if t[0]!=0 or np.any(np.diff(t)<=0):
        raise ValueError('Start at day zero and use increasing dates')


def ratio(a,b):
    return np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b!=0)


def aquifer(day,pressure,method,capacity,time_scale=1.):
    """Return cumulative influx. J for Schilthuis, C for Hurst, B for Carter-Tracy.
    time_scale is 1/a in days for Hurst or days/unit dimensionless time for CT.
    """
    t,p=vectors(day,pressure)
    axis(t)
    if (not np.isfinite([capacity,time_scale]).all() or capacity<0 or
            time_scale<=0 or np.any(p<=0)):
        raise ValueError('Invalid aquifer inputs')
    drop=p[0]-p
    if method=='schilthuis':
        rate=capacity*drop
    elif method=='hurst':
        if t[1]<=time_scale:
            raise ValueError('Hurst requires a*t > 1 after the initial date')
        rate=np.r_[0.,capacity*drop[1:]/np.log(t[1:]/time_scale)]
    elif method=='carter_tracy':
        td=t/time_scale
        we=np.zeros_like(td)
        for i,x in enumerate(td[1:],1):
            if x<=100:
                u=np.sqrt(x)
                top=370.529*u+137.582*x+5.69549*x*u
                bottom=328.834+265.488*u+45.2157*x+x*u
                dtop=370.529/(2*u)+137.582+1.5*5.69549*u
                dbottom=265.488/(2*u)+45.2157+1.5*u
                pd=top/bottom
                slope=(dtop-pd*dbottom)/bottom
            else:
                pd=.5*(np.log(x)+.80907)
                slope=.5/x
            den=pd-td[i-1]*slope
            if den<=0:
                raise ArithmeticError('Invalid Carter-Tracy response')
            we[i]=we[i-1]+(x-td[i-1])*(capacity*drop[i]-we[i-1]*slope)/den
        return we
    else:
        raise ValueError('Unknown aquifer model')
    return np.r_[0.,np.cumsum(.5*(rate[1:]+rate[:-1])*np.diff(t))]


@dataclass(frozen=True)
class Tank:
    swi: float=.2
    cf: float=4e-5
    cw: float=3e-5
    gas_cap: float=0.   # initial gas-cap volume / initial oil volume at reservoir conditions

    def solve(self,p,bo,bg,rs,bw,np_o,gp,wp,wi,gi,we):
        p,bo,bg,rs,bw,no,gp,wp,wi,gi,we=vectors(p,bo,bg,rs,bw,np_o,gp,wp,wi,gi,we)
        if not (np.isfinite([self.cf,self.cw,self.gas_cap]).all() and 0<=self.swi<1 and min(self.cf,self.cw,self.gas_cap)>=0):
            raise ValueError('Invalid tank properties')
        if np.any(np.array([p,bo,bg,bw])<=0) or np.any(rs<0):
            raise ValueError('Invalid PVT data')
        for a in [no,gp,wp,wi,gi]:
            if a[0]!=0 or np.any(np.diff(a)<0):
                raise ValueError('Cumulative production and injection must start at 0 and increase')
        if we[0]!=0:
            raise ValueError('Initial influx must be zero')
        gross=no*bo+(gp-no*rs)*bg+wp*bw
        support=wi*bw+gi*bg
        net=gross-support
        eo=bo-bo[0]+(rs[0]-rs)*bg
        eg=bo[0]*(bg/bg[0]-1)
        strain=(p[0]-p)/(1-self.swi)*bo[0]*(1+self.gas_cap)
        rock=strain*self.cf
        connate=strain*self.cw*self.swi
        e=eo+self.gas_cap*eg+rock+connate
        y=net-we
        if np.count_nonzero(abs(e)>1e-12)<2:
            raise ValueError('Need two or more informative expansion observations')
        n=e@y/(e@e)
        if n<=0 or not np.isfinite(n):
            raise ValueError('Nonphysical OOIP estimate')
        parts={'oil_solution':n*eo,'gas_cap':n*self.gas_cap*eg,'rock':n*rock,
               'connate_water':n*connate,'aquifer':we,'injection':support}
        return n,dict(expansion=e,corrected=y,gross=gross,net=net,
                      residual=y-n*e,campbell=ratio(net,e),
                      **{name:ratio(v,gross) for name,v in parts.items()})


def cole(bg,gp,wp,bw):
    """Conventional dry-gas diagnostic. No injection, negligible rock expansion."""
    bg,gp,wp,bw=vectors(bg,gp,wp,bw)
    if np.any(bg<=0) or np.any(bw<=0):
        raise ValueError('Invalid volume factor')
    if any(x[0]!=0 or np.any(np.diff(x)<0) for x in (gp,wp)):
        raise ValueError("Gas and water totals must start at zero and never decrease")
    return ratio(gp*bg+wp*bw,bg-bg[0])
