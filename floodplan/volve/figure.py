"""Rebuild the historical overview from the checked monthly series."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .study import history, OUT


def render():
    records=history()
    t=np.arange(104)
    dark,fg,muted="#0c172a","#f0f5ff","#aec0dd"
    fig,(ax,below)=plt.subplots(2,1,sharex=True,figsize=(12,5.6),facecolor=dark,
                                gridspec_kw={"height_ratios":[1.6,1]})
    fig.subplots_adjust(top=.79,bottom=.115,left=.095,right=.96,hspace=.28)
    fig.text(.05,.90,"Volve waterflood history",fontsize=18,color=fg,weight="bold")
    fig.text(.95,.91,"Equinor and Volve licence partners   /   Monthly averages",ha="right",color=muted)
    for a in (ax,below):
        a.set_facecolor(dark)
        a.spines[:].set_visible(False)
        a.tick_params(colors=muted,length=0,pad=7)
        a.grid(axis="y",color="#26394c")
        a.set_axisbelow(True)
        a.set_xlim(0,103)
    for k,label,color in [("oil","Oil","#5de8dc"),("water","Produced water","#ab9bfe"),
                          ("injected","Injected water","#ffbd79")]:
        v=[r[k]/r["days"]/1000 if r[k] is not None else np.nan for r in records]
        ax.plot(t,v,color=color,lw=2,label=label)
    ax.legend(loc="lower left",ncol=3,bbox_to_anchor=(0,.99),labelcolor=fg,frameon=False)
    ax.set_ylabel("Thousand Sm³/day",color=muted)
    below.set_ylabel("Water cut (%)",color=muted)
    below.set_ylim(0,100)
    wc=np.array([100*r["water_cut"] for r in records])
    below.plot(t,wc,lw=2,color="#82b4ff")
    below.fill_between(t,0,wc,color="#82b4ff",alpha=.17)
    below.set_xticks(range(11,104,12),range(2009,2017))
    below.annotate("April 2016    86.1%",(98,wc[98]),(69,20),color=fg,
                   arrowprops=dict(arrowstyle="->",color=muted))
    fig.savefig(OUT/"history.png",dpi=150)
    plt.close(fig)


if __name__=="__main__":
    render()
