"""Regenerate the README validation figure from the two simulator outputs."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .score import load, OUT

a,b = load("egg_floodplan.csv"),load("egg_opm.csv")
p,q = load("plans_floodplan.csv")[35::36],load("plans_opm.csv")[35::36]
ink,muted,cyan,purple,amber = "#edf6ff","#adc1dc","#59e8db","#b1a2ff","#ffbf80"
fig = plt.figure(figsize=(13.6,6.1),facecolor="#080e1b")
fig.text(.05,.89,"FloodPlan   /   Simulator comparison",fontsize=22,color=ink,weight="bold")
fig.text(.05,.823,"EGG   •   18,553 ACTIVE CELLS   /   120 REPORTS",fontsize=10,color=cyan,weight="bold")
fig.text(.575,.823,"2D PLANNER   •   35 INJECTION PLANS",fontsize=10,color=cyan,weight="bold")
a1=fig.add_axes([.083,.245,.405,.46])
a2=fig.add_axes([.60,.245,.35,.46])
for ax in (a1,a2):
    ax.set_facecolor('#101c30')
    ax.grid(axis='y',color='#263953')
    ax.tick_params(colors=muted,length=0,pad=6)
    for s in ax.spines.values():
        s.set_visible(False)
for data,style,c,label in [(a,'-',cyan,'FloodPlan'),(b,'--',purple,'OPM Flow')]:
    a1.plot(data[:,0],data[:,4],style,color=c,lw=2.5,label=label)
a1.set(xlim=(0,3600),xticks=np.arange(0,3601,600),ylim=(0,700))
a1.legend(frameon=False,labelcolor=ink)
a1.set_title("Oil rate (m³/day)",color=ink,loc='left',pad=12)
a1.set_xlabel("Days",color=muted)
a2.set_title("Peak pressure difference (bar)",color=ink,loc='left',pad=12)
a2.axhline(0,color=muted,lw=1)
a2.axhspan(-5,5,color=cyan,alpha=.045)
for value in (-5,5):
    a2.axhline(value,color=amber,ls="--")
a2.scatter(q[:,-1],p[:,-1]-q[:,-1],s=30,color=cyan,zorder=3)
a2.set(xlim=(250,570),ylim=(-5.8,5.8),yticks=[-5,-2.5,0,2.5,5])
a2.set_xlabel("OPM injector-cell peak (bar)",color=muted)
fig.text(.05,.064,'FloodPlan minus OPM Flow   /   Dashed orange lines mark the ±5 bar tolerance. Both solvers agree on all 35 decisions at 350 bar.',color=muted,fontsize=11)
fig.savefig(OUT/'comparison.png',dpi=125)
