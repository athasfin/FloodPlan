"""Horizontal incompressible water-oil model. Units: m, day, bar, mD, cP, reservoir m³."""
from dataclasses import dataclass
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from .rock import RockGrid, NX, NY, N, DX, H, PHI, geology

# Uniform reference constants retained for the independent 1D line problem.
PV = DX**2 * H * PHI
SWI, SOR = .2, .2
OOIP = PV * N * (1 - SWI)
INJ = [3*NX+1, 11*NX+1]
PRO = [3*NX+19, 11*NX+19]
GRID = np.arange(N).reshape(NY, NX)
LEFT = np.r_[GRID[:, :-1].ravel(), GRID[:-1].ravel()]
RIGHT = np.r_[GRID[:, 1:].ravel(), GRID[1:].ravel()]
# 1 mD in m² × Pa/bar × seconds/day ÷ Pa·s per cP.
DARCY = 9.869233e-16 * 1e5 * 86400 / .001


X_FACE = (RIGHT - LEFT == 1)
FREE = np.ones(N, bool)
FREE[PRO] = False
REFERENCE = RockGrid.reference()


def conductance(sw, rock):
    """TPFA on square cells, using the tensor component normal to each face."""
    mobility, _ = fluid(sw)
    ax, ay = rock.kx * mobility, rock.ky * mobility
    al = np.where(X_FACE, ax[LEFT], ay[LEFT])
    ar = np.where(X_FACE, ax[RIGHT], ay[RIGHT])
    return DARCY * H * 2 / (1 / al + 1 / ar)


def fluid(sw):
    s = np.clip((sw-SWI)/(1-SOR-SWI), 0, 1)
    water, oil = .35*s**2/.6, .85*(1-s)**2/3.
    return water+oil, water/(water+oil)


def pressure(sw, source, k, *, legacy=False, previous=None):
    """Harmonic rock transmissibility with upstream mobility on each face.

    Re-solve after changes in flow direction. The old harmonic total
    conductance is retained solely for the v0.2/v0.3 regression.
    """
    rock = k if isinstance(k, RockGrid) else RockGrid(k, k, PHI)
    i, j = LEFT, RIGHT
    if legacy:
        t = conductance(sw, rock)
    else:
        mobility = fluid(sw)[0]
        ki = np.where(X_FACE, rock.kx[i], rock.ky[i])
        kj = np.where(X_FACE, rock.kx[j], rock.ky[j])
        trans = 2*DARCY*H/(1/ki+1/kj)
        direction = np.ones(len(i), bool) if previous is None else previous>=0
    dp = np.zeros(N)
    for _ in range(16):
        if not legacy:
            t = trans*np.where(direction, mobility[i], mobility[j])
        lap = coo_matrix((np.r_[t,t,-t,-t],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(N,N)).tocsr()
        dp[FREE] = spsolve(lap[FREE][:,FREE], source[FREE])
        q = t*(dp[i]-dp[j])
        if legacy:
            break
        direction = q>=0
        change = trans*np.where(direction,mobility[i],mobility[j])-t
        if np.max(np.abs(change*(dp[i]-dp[j]))) < 1e-10:
            break
    else:
        raise ArithmeticError("Upstream directions did not converge")
    produced = -(lap @ dp)[PRO]
    if not np.all(np.isfinite(dp)) or not np.all(np.isfinite(q)):
        raise ArithmeticError('Pressure solve failed. Check the grid conditioning.')
    return 200+dp, q, produced


def flow_residual(q, source, prod):
    expected = source.copy()
    expected[PRO] -= prod
    divergence = np.bincount(LEFT, q, minlength=N) - np.bincount(RIGHT, q, minlength=N)
    return float(np.max(np.abs(divergence - expected)))


@dataclass(frozen=True)
class Plan:
    rate: float
    north: float


def simulate(plan, refresh=10, cfl=.65, periods=36, k=None, *, rock=None, startup=.5, legacy=False):
    """30-day reports, pressure intervals capped by startup for the first month."""
    if any(isinstance(v, (bool, np.bool_)) for v in (plan.rate,plan.north,refresh,cfl,startup,periods)):
        raise ValueError("Boolean time or injection control")
    if not (0 < plan.rate <= 10000 and 0 <= plan.north <= 1 and
            0 < startup <= 30 and 0 < refresh <= 30 and 0 < cfl <= 1 and isinstance(periods, (int, np.integer)) and periods > 0):
        raise ValueError('Invalid plan or time controls')
    if periods > 2000000 or refresh < periods*30./2000000 or startup < 30./2000000:
        raise ValueError("Pressure work exceeds the transport budget")
    if k is not None and rock is not None:
        raise ValueError('Use rock or legacy isotropic k, never both')
    if rock is None:
        rock = REFERENCE if k is None else RockGrid(k, k, PHI)
    if not isinstance(rock, RockGrid):
        raise TypeError('rock must be a RockGrid')
    pv = rock.pv
    initial_oil = pv.sum() * (1 - SWI)
    elapsed = flow_error = 0.
    substeps = 0
    source = np.zeros(N)
    source[INJ] = plan.rate*np.array([plan.north, 1-plan.north])
    sw = np.full(N, SWI)
    oil = water = peak = err = 0.
    rows = []
    for m in range(periods+1):
        if m:
            old_oil, old_water = oil, water
            remaining = 30.
            while remaining > 1e-10:
                # Sample the early mobility change before switching to long blocks.
                block = min(refresh, remaining, startup if m == 1 else 30.)
                remaining -= block
                up = np.where(q>=0, LEFT, RIGHT)
                outgoing = np.bincount(up,weights=abs(q),minlength=N)
                outgoing[PRO] += prod
                # Bound on dfw/dSw is below 4 for the specified fluid.
                needed = block * 4 * np.max(outgoing / pv) / cfl
                if not np.isfinite(needed) or needed > 100000 or substeps + max(1,np.ceil(needed)) > 2000000:
                    raise ArithmeticError('Excessive transport work. Check pore volumes and time controls.')
                steps = max(1, int(np.ceil(needed)))
                substeps += steps
                dt = block/steps
                for _ in range(steps):
                    fw = fluid(sw)[1]
                    flux = q*fw[up]
                    net = (source + np.bincount(RIGHT,flux,minlength=N)
                           - np.bincount(LEFT,flux,minlength=N))
                    wp = prod*fw[PRO]
                    net[PRO] -= wp
                    water += dt*wp.sum()
                    oil += dt*(prod-wp).sum()
                    sw += dt/pv*net
                    elapsed += dt
                    delta = pv @ (sw-SWI)
                    err = max(err, abs(elapsed*plan.rate-water-delta),
                              abs(initial_oil-pv @ (1-sw)-oil))
                    if not np.all((sw>=SWI-1e-9)&(sw<=1-SOR+1e-9)):
                        raise ArithmeticError('Nonphysical saturation')
                p, q, prod = pressure(sw, source, rock, legacy=legacy, previous=q)
                flow_error = max(flow_error, flow_residual(q, source, prod))
                peak = max(peak, p.max())
        else:
            p, q, prod = pressure(sw, source, rock, legacy=legacy)
            flow_error = flow_residual(q, source, prod)
            peak = p.max()
        injected = m*30*plan.rate
        stored = pv @ (sw-SWI)
        e_w = injected-water-stored
        e_o = initial_oil-pv @ (1-sw)-oil
        err = max(err,abs(e_w),abs(e_o))
        if err > 1e-5 or flow_error > 1e-7:
            raise ArithmeticError('Conservation tolerance exceeded')
        qo = (oil-old_oil)/30 if m else None
        qw = (water-old_water)/30 if m else None
        rows.append(dict(day=m*30,oil=oil,water=water,injected=injected,stored=stored,
                         qo=qo,qw=qw,wc=qw/plan.rate if m else None,rf=oil/initial_oil,
                         flow_error=flow_error,substeps=substeps,
                         peak=peak,error=err,oil_error=e_o,water_error=e_w,
                         sw=sw.copy(),p=p.copy()))
    return rows
