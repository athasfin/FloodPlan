"""Cell-centred diagonal rock tensor and storage. Rows run north to south."""
import csv
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

NX, NY = 21, 15
N = NX * NY
DX, H, PHI = 25., 12., .2
COLUMNS = ['row', 'column', 'kx_md', 'ky_md', 'phi']


def geology():
    """Original channel and baffle, retained as the east-west field."""
    y, x = np.indices((NY, NX))
    channel = 3.5 + 1.6*np.sin(x/3)
    k = 90 + 540*np.exp(-((y-channel)/1.7)**2)
    k += 120*np.exp(-((y-10)**2+(x-14)**2)/15)
    k[7:9, 4:15] *= .19
    return k.ravel()


def _cells(value, name):
    a = np.asarray(value)
    if a.shape not in ((), (N,), (NY, NX)) or a.dtype.kind not in 'iuf':
        raise ValueError(f'{name} needs a scalar, {N} cells or {NY} rows by {NX} columns')
    a = np.broadcast_to(a.reshape(-1), (N,)).astype(float, copy=True)
    if not np.isfinite(a).all() or np.any(a <= 0):
        raise ValueError(f'{name} must be positive and finite')
    if name == 'phi' and np.any(a >= 1):
        raise ValueError('Porosity must be a fraction below one')
    a.flags.writeable = False
    return a


@dataclass(frozen=True, eq=False)
class RockGrid:
    kx: np.ndarray
    ky: np.ndarray
    phi: np.ndarray
    pv: np.ndarray = field(init=False)

    def __post_init__(self):
        for name in ('kx', 'ky', 'phi'):
            object.__setattr__(self, name, _cells(getattr(self, name), name))
        pv = DX**2 * H * self.phi
        pv.flags.writeable = False
        object.__setattr__(self, 'pv', pv)

    @classmethod
    def reference(cls):
        # Synthetic deterministic texture. Preserve the mean porosity of v0.2
        # to isolate spatial effects at a common total pore volume.
        y, x = np.indices((NY, NX))
        k = geology()
        ratio = (.5 + .16*np.cos((x-3)/4) + .09*np.sin(y/2)).ravel()
        u = np.log(k) + (.4*np.sin((x+y)/3)).ravel()
        phi = PHI + .12*(u-u.mean())/np.ptp(u)
        return cls(k, k*ratio, phi)

    @classmethod
    def from_csv(cls, path):
        with Path(path).open(encoding='utf-8-sig', newline='') as f:
            return cls.read(f)

    @classmethod
    def read(cls, stream):
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != COLUMNS:
            raise ValueError('Required CSV header is ' + ','.join(COLUMNS))
        cells = np.full((3, N), np.nan)
        seen = set()
        for line, row in enumerate(rows, start=2):
            if len(row) != 5:
                raise ValueError(f'Expected five fields on line {line}')
            y, x = map(int, row[:2])
            if not (1 <= y <= NY and 1 <= x <= NX) or (y, x) in seen:
                raise ValueError(f'Duplicate or invalid cell on line {line}')
            seen.add((y, x))
            cells[:, (y-1)*NX+x-1] = list(map(float, row[2:]))
        if len(seen) != N:
            raise ValueError(f'Expected {N} unique cells, received {len(seen)}')
        return cls(*cells)

    def records(self):
        for i in range(N):
            yield dict(row=i//NX+1, column=i%NX+1, kx_md=self.kx[i],
                       ky_md=self.ky[i], phi=self.phi[i])
