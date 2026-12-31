"""Regenerate the README figure with python -m ensemble.figure."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import numpy as np
from .forecast import OUT, DAYS, LEVELS, read


def render():
    history, _ = read(list(range(100)), "case")
    oil = history[:,:,1]/1000
    low, mid, high = np.quantile(oil, LEVELS, axis=0)
    spread = high-low
    j = spread.argmax()
    dark, fg, muted, teal, lilac = "#0d182a","#f3f9ff","#b2c6df","#61e5d9","#b7a4ff"
    fig, (left,right) = plt.subplots(1,2,figsize=(12,4.45),facecolor=dark,
                                     gridspec_kw={"width_ratios":[1.35,1]})
    fig.subplots_adjust(left=.075,right=.976,top=.76,bottom=.20,wspace=.22)
    fig.text(.04,.893,"Oil production across 100 Egg realizations",color=fg,
             fontsize=18,weight="bold")
    fig.text(.96,.90,"8 injectors    /    4 producers    /    7 layers",
             color=teal,fontsize=11,ha="right")
    for ax in (left,right):
        ax.set_facecolor(dark)
        ax.tick_params(colors=muted,length=0,pad=7)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#273951")
        ax.set_xticks([0,900,1800,2700,3600])
        ax.set_xlim(0,3600)
        ax.set_xlabel("Days",color=muted,labelpad=9)
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    left.set_title("Cumulative oil · thousand rm³",loc="left",color=fg,pad=13)
    left.plot(DAYS,oil.T,color=muted,alpha=.085,lw=.7)
    left.fill_between(DAYS,low,high,color=lilac,alpha=.46,label="P90 to P10")
    left.plot(DAYS,mid,color=teal,lw=2,label="Median")
    left.legend(loc="lower right",frameon=False,labelcolor=fg)
    left.set_ylim(0,540)
    right.set_title("P10 − P90 spread · thousand rm³",loc="left",color=fg,pad=13)
    right.fill_between(DAYS,0,spread,color=lilac,alpha=.14)
    right.plot(DAYS,spread,color=lilac,lw=2)
    right.set_ylim(0,40)
    for idx, offset in [(j,(10,0)),(-1,(-55,12))]:
        right.scatter(DAYS[idx],spread[idx],s=34,color=teal,clip_on=False,zorder=4)
        right.annotate(f"{spread[idx]:.2f}",(DAYS[idx],spread[idx]),
                       xytext=offset,textcoords="offset points",color=fg,weight="bold")
    fig.savefig(OUT/"oil.png",dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    render()
