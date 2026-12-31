"""Seven-layer Egg case. Incompressible pressure and explicit water transport.

All rates are reservoir m³/d, permeability mD, pressure bar, length m.
Indices in the published deck start at 1. Arrays use (layer, row, column).
"""
from pathlib import Path
import hashlib
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import cg
from . import DARCY

WELLS = [(5,57), (30,53), (2,35), (27,29), (50,35), (8,9), (32,2), (57,6),
         (16,43), (35,40), (23,16), (43,18)]
PV = .2*8*8*4
RATE = 79.5
DG = 100*9.80665/1e5
TABLE = np.array([
    [.10,0,.8], [.20,0,.8], [.25,.0002731,.58082], [.30,.0021848,.41010],
    [.35,.0073737,.28010], [.40,.017478,.18378], [.45,.034138,.11473],
    [.50,.058990,.067253], [.55,.093673,.036301], [.60,.13983,.017506],
    [.65,.19909,.0071706], [.70,.27310,.0022688], [.75,.36350,.0004482],
    [.80,.47192,.000028], [.85,.6,0], [.90,.74939,0]])
INPUTS = {
    "ACTIVE.INC": "196196383777a4c17d5131a675f3d601b0f22baef70a84ed66e993703e75b9f6",
    "mDARCY.INC": "5d6a9cd8b1d4bcbec91cca76f648cf00002ab221bb85251164af66f90be487c1"}


def read_grid(folder):
    arrays = []
    for name, digest in INPUTS.items():
        text = (Path(folder)/name).read_text(encoding="ascii")
        if hashlib.sha256(text.replace("\n","\r\n").encode()).hexdigest() != digest:
            raise ValueError(f"Unrecognized Egg input {name}")
        arrays.append(np.array(text.split("/")[0].split()[1:],float).reshape(7,60,60))
    mask, k = arrays
    return mask.astype(bool), k


def phases(sw):
    return (np.interp(sw,TABLE[:,0],TABLE[:,1]),
            np.interp(sw,TABLE[:,0],TABLE[:,2]) / 5)


class Egg:
    """TPFA on active cells with eight coupled injectors and four BHP producers."""
    def __init__(self, folder=None, *, grid=None):
        if (grid is None) == (folder is None):
            raise ValueError("Supply one Egg input")
        if grid is None:
            active, k = read_grid(folder)
            kz = None
        else:
            active, k, kz = grid
            if (active.dtype != bool or active.shape != (7, 60, 60)
                    or any(a.shape != active.shape or not np.isfinite(a).all()
                           or a.min() <= 0 for a in (k, kz))):
                raise ValueError("Invalid Egg grid")
        n = self.n = int(active.sum())
        ids = np.full(active.shape, -1)
        ids[active] = np.arange(n)
        self.depth = np.nonzero(active)[0]*4.
        # Positive orientations run east, south, then down. Count each face once.
        left, right, factors = [], [], []
        for axis, factor in [(2,4.),(1,4.),(0,1.6)]:
            a = np.moveaxis(ids,axis,0)
            ok = (a[:-1]>=0)&(a[1:]>=0)
            left.append(a[:-1][ok])
            right.append(a[1:][ok])
            factors.append(np.full(ok.sum(),factor))
        self.i, self.j = i, j = np.concatenate(left), np.concatenate(right)
        self.v = slice(len(i)-len(left[-1]),None)
        k = k[active]
        self.t = DARCY*np.concatenate(factors)*2/(1/k[i]+1/k[j])
        if kz is not None:
            # The ensemble supplies rounded vertical values in mD.
            z, v = kz[active], self.v
            self.t[v] = DARCY*16*2/(1/z[i[v]]+1/z[j[v]])
        self.gravity = self.t[self.v]*DG*4
        cells = np.array([ids[:,y-1,x-1] for x,y in WELLS]).ravel()
        if n != 18553 or np.any(cells < 0):
            raise ValueError("Egg active mask or completion mismatch")
        self.inject, self.produce = cells[:56], cells[56:]
        self.node = np.repeat(np.arange(n,n+8),7)
        self.wi = 2*np.pi*DARCY*4*k[cells]/np.log(.14*np.hypot(8,8)/.1)
        self.u = np.zeros(n+8)
        self.ids = np.arange(n+8)
        self.edges = np.r_[i,self.inject]
        self.ends = np.r_[j,self.node]
        self.row = np.r_[self.ids,self.edges,self.ends]
        self.col = np.r_[self.ids,self.ends,self.edges]

    def pressure(self, sw, rate=RATE):
        # u = p - 395 - oil hydrostatic head from the first completion.
        w,o = phases(sw)
        total = w+o
        i,j,v = self.i,self.j,self.v
        harmonic = lambda a,b: 2*a*b/(a+b)
        face = self.t*harmonic(total[i],total[j])
        buoy = self.gravity*harmonic(w[i[v]]+1e-30,w[j[v]]+1e-30)
        inj,pro = self.inject,self.produce
        ti = self.wi[:56]*total[inj]
        tp = self.wi[56:]*total[pro]
        # Well columns have injection-water or mixed produced-fluid density.
        head = self.depth[inj]*DG
        fw = w[pro]/total[pro]
        blend = (fw*tp).reshape(4,7).sum(1)/tp.reshape(4,7).sum(1)
        tail = self.depth[pro]*DG*blend.repeat(7)
        c = np.r_[face,ti]
        diag = (np.bincount(self.edges,c,minlength=self.n+8)
                +np.bincount(self.ends,c,minlength=self.n+8))
        diag[pro] += tp
        rhs = np.zeros_like(diag)
        rhs[i[v]] -= buoy
        rhs[j[v]] += buoy
        rhs[inj] += ti*head
        rhs[pro] += tp*tail
        rhs[self.n:] = rate-(ti*head).reshape(8,7).sum(1)
        mat = coo_matrix((np.r_[diag,-c,-c],(self.row,self.col)),shape=(len(rhs),)*2).tocsr()
        u,info = cg(mat,rhs,x0=self.u,M=diags(1/diag),rtol=2e-11,maxiter=2000)
        if info or not np.isfinite(u).all():
            raise ArithmeticError("Egg pressure solver failed")
        self.u = u
        q = face*(u[i]-u[j])
        q[v] += buoy
        qi = ti*(u[self.node]+head-u[inj])
        qp = tp*(u[pro]-tail)
        if min(qp.min(),qi.min()) < -1e-7:
            raise ArithmeticError(f"Crossflow outside model: {qi.min()}, {qp.min()}")
        return q,qi,qp,np.max(abs(mat@u-rhs))

    def simulate(self, days=3600, refresh=10, cfl=.78, *, observe=None, rates=None):
        if (any(isinstance(v,(bool,np.bool_)) for v in (days,cfl,refresh)) or
                not isinstance(days,(int,np.integer)) or
                not (0<days<=60000000 and days%30==0 and 0<cfl<=1 and days/2000000<=refresh<=30)):
            raise ValueError("Invalid time controls")
        rates = np.full(days//30,RATE) if rates is None else np.asarray(rates,float)
        if rates.shape != (days//30,) or not np.isfinite(rates).all() or rates.min()<=0:
            raise ValueError("Supply one positive per-injector rate per reporting interval")
        substeps = 0
        injected = 0.
        sw = np.full(self.n,.1)
        i,j,v = self.i,self.j,self.v
        iv,jv = i[v],j[v]
        water = oil = balance = residual = 0.
        history = []
        for day in range(30,days+1,30):
            rate = rates[day//30-1]
            injected += 240*rate
            remaining = 30.
            while remaining>1e-9:
                block = min(remaining,refresh,1 if day==30 else 30)
                remaining -= block
                q,qi,qp,err = self.pressure(sw,rate)
                residual = max(residual,err)
                up = np.where(q>=0,i,j)
                outgoing = np.bincount(up,abs(q),minlength=self.n)
                outgoing[self.produce] += qp
                # Derivative bounds for tabulated fractional flow and gravity split.
                stiffness = 6*outgoing
                stiffness[iv] += 3.1*self.gravity
                stiffness[jv] += self.gravity
                needed = max(1.,float(np.ceil(block*stiffness.max()/PV/cfl)))
                if not np.isfinite(stiffness).all() or substeps + needed > 2000000:
                    raise ArithmeticError("Excessive transport work or invalid flux")
                steps = int(needed)
                substeps += steps
                dt = block/steps
                for _ in range(steps):
                    w,o = phases(sw)
                    f = w/(w+o)
                    flux = q*f[up]
                    # Downward segregation of heavy water counter to light oil.
                    a,b = w[iv],o[jv]
                    flux[v] += self.gravity*a*b/(a+b+1e-30)
                    net = (np.bincount(j,flux,minlength=self.n)
                           -np.bincount(i,flux,minlength=self.n))
                    net[self.inject] += qi
                    wp = qp*f[self.produce]
                    net[self.produce] -= wp
                    sw += dt/PV*net
                    if not np.all((sw>=.1-1e-7)&(sw<=.9+1e-7)):
                        raise ArithmeticError(f"Invalid saturation {sw.min()}, {sw.max()}")
                    water += dt*wp.sum()
                    oil += dt*(qp-wp).sum()
            q,qi,qp,err = self.pressure(sw,rate)
            residual = max(residual,err)
            f = phases(sw[self.produce])
            qw = qp*f[0]/(f[0]+f[1])
            qop = (qp-qw).reshape(4,7).sum(1)
            stored = PV*(sw-.1).sum()
            balance = max(balance,abs(oil-stored),abs(injected-water-stored))
            p = self.u[:self.n]+395+self.depth*.08825985
            if observe is not None:
                observe(day, sw, p)
            history.append([day,oil,water,injected,qop.sum(),qw.sum(),qi.sum(),
                            p.mean(),*(395+self.u[self.n:]),*qop])
        return np.array(history),float(balance),float(residual)
