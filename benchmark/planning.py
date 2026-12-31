"""Build and run independent OPM Flow decks for the public 2D case."""
from pathlib import Path
import subprocess
import numpy as np
from floodplan.sim import REFERENCE, NX, NY, INJ, PRO

CASES = [(r,n) for r in range(200,601,100) for n in range(20,81,10)]


def deck(rate,north):
    def array(values):
        return '\n'.join(' '.join(f'{x:.12g}' for x in row)
                         for row in values.reshape(NY,NX))
    s = np.linspace(0.,1.,121)
    table = '\n'.join(f'{.2+.6*u:.5f} {.35*u*u:.12g} {.85*(1-u)**2:.12g} 0' for u in s)
    coords = [(i%NX+1,i//NX+1) for i in INJ+PRO]
    specs, comp = [], []
    for j,(x,y) in enumerate(coords):
        fluid = 'WATER' if j<2 else 'OIL'
        specs.append(f"'W{j}' 'FIELD' {x} {y} 1006 '{fluid}' /")
        # Large finite conductance approximates the simulator's Dirichlet cells.
        comp.append(f"'W{j}' {x} {y} 1 1 'OPEN' 1* 100000 0.2 /")
    return f"""RUNSPEC
TITLE
FloodPlan 2D reference
METRIC
OIL
WATER
DIMENS
 21 15 1 /
TABDIMS
 1 1 130 /
WELLDIMS
 4 1 2 4 /
UNIFOUT
START
 1 JAN 2020 /
GRID
DX
 315*25 /
DY
 315*25 /
DZ
 315*12 /
TOPS
 315*1000 /
PORO
{array(REFERENCE.phi)}
/
PERMX
{array(REFERENCE.kx)}
/
PERMY
{array(REFERENCE.ky)}
/
PERMZ
 315*100 /
PROPS
DENSITY
 900 1000 1 /
PVCDO
 200 1 1E-9 3 0 /
PVTW
 200 1 1E-9 0.6 0 /
ROCK
 200 0 /
SWOF
{table}
/
SOLUTION
PRESSURE
 315*200 /
SWAT
 315*0.2 /
SUMMARY
FOPT
FWPT
FWIT
BPR
 2 4 1 /
 2 12 1 /
/
SCHEDULE
WELSPECS
{chr(10).join(specs)}
/
COMPDAT
{chr(10).join(comp)}
/
WCONPROD
 'W2' 'OPEN' 'BHP' 5* 200 /
 'W3' 'OPEN' 'BHP' 5* 200 /
/
WCONINJE
 'W0' 'WATER' 'OPEN' 'RATE' {rate*north/100} 1* 1000 /
 'W1' 'WATER' 'OPEN' 'RATE' {rate*(100-north)/100} 1* 1000 /
/
TSTEP
 60*0.5 1050*1 /
END
"""


def execute(rate,north):
    from resdata.summary import Summary
    case = f'PLAN{rate}_{north}'
    folder = Path('private')/case
    folder.mkdir(parents=True,exist_ok=True)
    (folder/f'{case}.DATA').write_text(deck(rate,north))
    run = subprocess.run(['flow',case+'.DATA'],cwd=folder,stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT,text=True)
    if run.returncode:
        raise RuntimeError(run.stdout[-2000:])
    s = Summary(str(folder/case))
    times = np.array(s.days)
    bp = [k for k in s.keys() if k in ('BPR:2,4,1','BPR:2,12,1')]
    if len(bp)!=2:
        raise ValueError(str(list(s.keys())))
    indices = [np.where(np.isclose(times,d))[0][-1] for d in range(30,1081,30)]
    cum = [s.numpy_vector(k)[indices] for k in ['FOPT','FWPT','FWIT']]
    peak = np.maximum.accumulate(np.maximum(*(s.numpy_vector(k) for k in bp)))[indices]
    data = np.array([times[indices],*cum,peak]).T
    np.savetxt(folder/"summary.csv", data, delimiter=",", fmt="%.10g")
    return data


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        for (rate,north),data in zip(CASES,pool.map(lambda case: execute(*case),CASES)):
            for row in data:
                print('PLAN',rate,north,*[f'{x:.10g}' for x in row])
