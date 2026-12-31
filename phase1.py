"""Phase 1 numerical outputs and chart arrays shared by both front ends."""
import csv
from pathlib import Path
import numpy as np
from floodplan.mbe import Tank, aquifer, cole
from floodplan.mbe.diagnostics import hall,chan
from floodplan.sim import SWI,SOR,fluid,PV,N
from floodplan.sim.analytical import welge,numerical_breakthrough

ROOT=Path(__file__).resolve().parent


def read(path):
    data=np.genfromtxt(path,delimiter=',',names=True,encoding='utf-8')
    return {x:data[x] for x in data.dtype.names}


def clean(x):
    return [float(v) if np.isfinite(v) else None for v in x]


def save(name,**cols):
    with (ROOT/'results'/name).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(cols)
        w.writerows(zip(*(clean(a) for a in cols.values()),strict=True))


def calculate():
    oil=read(ROOT/'samples/oil.csv')
    t=oil.pop('day')
    n,a=Tank(gas_cap=.1).solve(**oil)
    influx={method:aquifer(t,oil['p'],method,c,ts) for method,c,ts in [
        ('schilthuis',.5,1),('hurst',2.,3.),('carter_tracy',10.,10.)]}
    save('tank.csv',day=t,**a,**influx)
    gas=read(ROOT/'samples/gas.csv')
    tg=gas.pop('day')
    g=cole(**gas)
    save('cole.csv',day=tg,gp=gas['gp'],apparent_gas=g)
    w=read(ROOT/'samples/wells.csv')
    v,h,slope=hall(t,w['qi'],w['bhp'],w['pavg'])
    wor,dw=chan(t,w['qo'],w['qw'])
    save('diagnostics.csv',day=t,volume=v,hall=h,hall_slope=slope,wor=wor,dwor=dw)
    sw=np.linspace(SWI,1-SOR,151)
    bl=welge(PV*N,400)
    fw=fluid(sw)[1]
    tangent=bl['slope']*(sw-SWI)
    tangent[tangent>1]=np.nan
    save('welge.csv',sw=sw,fw=fw,tangent=tangent)
    cells=[50,100,200,400,800]
    bt,err=zip(*(numerical_breakthrough(x) for x in cells))
    save('front.csv',cells=cells,numerical_pvi=bt,welge_pvi=[bl['pvi_bt']]*5,
         relative_error_pct=(np.array(bt)/bl['pvi_bt']-1)*100,balance=err)
    def plot(title,units,note,x,log=False,**series):
        return dict(title=title,units=units,note=note,x=clean(x),log=log,
                    series={k:clean(v) for k,v in series.items()})
    return [
        plot('Havlena–Odeh','Expansion (rm³/Sm³) → corrected withdrawal (rm³)',
             f'With known gas ratio m = 0.10 and supplied influx, the slope recovers {n:,.0f} Sm³ of oil. This is a constructed recovery test.',
             a['expansion'],withdrawal=a['corrected'],fit=n*a['expansion']),
        plot('Drive indices','Day → fraction of gross withdrawal',
             'Expansion, aquifer and injection contributions sum to one for this exact example. Initial ratios are undefined.',
             t,**{k:a[k] for k in ['oil_solution','gas_cap','rock','connate_water','aquifer','injection']}),
        plot('Campbell · oil','Cumulative oil (Sm³) → apparent oil (Sm³)',
             'Net withdrawal divided by total expansion rises above the known inventory because aquifer influx is left in the numerator.',
             oil['np_o'],apparent=a['campbell'],known=np.full_like(t,n)),
        plot('Cole · dry gas','Cumulative gas (Sm³) → apparent gas (Sm³)',
             'A separate closed dry-gas tank with no water drive gives a horizontal line at 20 million Sm³. The zero-expansion point is omitted.',
             gas['gp'],apparent=g),
        plot('Aquifer influx','Day → cumulative reservoir m³',
             'Three uncalibrated response models for the same pressure history. Only Schilthuis generated this example. Lines are scenarios, not rankings.',
             t,**influx),
        plot('Hall · injector','Injected m³ → integral of pressure difference (bar·day)',
             'At day 360 the imposed resistance changes from 0.08 to 0.12 bar·day/m³. Check pressure reference, operating time and fluid quality before inferring damage.',
             v,hall=h),
        plot('Chan · producer','Day → WOR and derivative (1/day) · both axes log₁₀',
             'Positive values only. A rising derivative warrants investigation. It cannot identify coning or channeling alone.',
             t,True,WOR=wor,derivative=dw),
        plot('Buckley–Leverett & Welge','Water saturation → water fractional flow',
             f"Shock saturation {bl['shock_sw']:.4f}. 1D arrival at {bl['pvi_bt']:.4f} injected pore volumes (PVI). This line model uses the 2D fluid, without its heterogeneity.",
             sw,flow=fw,tangent=tangent),
        plot('Grid refinement','1D grid cells → breakthrough PVI',
             'The last cell crosses the midpoint between initial and shock saturation. This convergence check applies only to the uniform 1D transport stencil.',
             cells,numerical=bt,analytical=[bl['pvi_bt']]*5)]


if __name__=='__main__':
    calculate()
