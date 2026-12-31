"""Generate the README figure from the archived holdout predictions."""
import base64
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from .model import OUT


def main():
    cases = json.loads((OUT/"layer4.json").read_text())
    lo,hi,src = cases["25"][1][0]
    maps = np.frombuffer(base64.b64decode(src),dtype="u1").reshape(2,60,60)
    records = np.genfromtxt(OUT/"holdout.csv",delimiter=",",names=True)[119::120]
    band = json.loads((OUT/"scores.json").read_text())["interval_half_width_rm3"]
    x,y = records["oil_ref"]/1000,records["oil_ml"]/1000
    dark,light,teal,muted = "#0c172a","#f0f5ff","#5de8dc","#aec0dd"
    cmap=LinearSegmentedColormap.from_list("water",["#31306d","#3654a1","#1da1ac","#62e0af","#ffe577"])
    fig=plt.figure(figsize=(13,5),facecolor=dark)
    fig.text(.035,.90,"Water saturation at day 900",color=light,fontsize=16,weight="bold")
    fig.text(.035,.832,"Egg 25    /    Layer 4    /    Largest final oil error in the test set",
             color=muted,fontsize=11)
    for i,name in enumerate(["Full simulator","Hybrid ML"]):
        ax=fig.add_axes([.03+.269*i,.197,.256,.555])
        ax.set_axis_off()
        ax.set_title(name,color=light,fontsize=11)
        img=ax.imshow(np.ma.masked_equal(maps[i],255)/254*(hi-lo)+lo,
                      cmap=cmap,vmin=.1,vmax=.9,interpolation="nearest")
    cb=fig.colorbar(img,cax=fig.add_axes([.073,.135,.435,.021]),orientation="horizontal",
                    ticks=[.1,.3,.5,.7,.9])
    cb.ax.tick_params(colors=muted,length=0,pad=5)
    cb.outline.set_visible(False)
    fig.text(.605,.90,"Day 3,600 oil · 20 test cases",color=light,fontsize=16,weight="bold")
    fig.text(.605,.832,"Orange points fall outside the nominal 90% interval",
             color=muted,fontsize=11)
    ax=fig.add_axes([.651,.165,.304,.58],facecolor=dark)
    r=np.array([488,514])
    ax.fill_between(r,r-band/1000,r+band/1000,color=teal,alpha=.12)
    ax.plot(r,r,color=muted,ls="--",lw=1)
    ax.scatter(x,y,c=np.where(abs(y-x)*1000>band,"#ffaf6f",teal),s=49,edgecolor=dark,zorder=3)
    ax.set_xlim(*r)
    ax.set_ylim(*r)
    ax.spines[:].set_visible(False)
    ax.grid(color="#273952")
    ax.set_xlabel("Simulator · thousand rm³",color=muted)
    ax.set_ylabel("Hybrid ML · thousand rm³",color=muted)
    ax.tick_params(colors=muted,length=0,pad=6)
    fig.savefig(OUT/"validation.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":
    main()
