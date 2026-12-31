"""Regenerate the portfolio plate from build.py outputs."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from floodplan.opt import value

root = Path(__file__).resolve().parent
d = json.loads((root/'results/data.json').read_text())
valid = [m for m in d['models'] if m['rows'][-1]['peak']<=350]
best = max(valid,key=lambda m:value(m['rows']))
z = best['rows'][-1]
base = d['models'][d['base']]
ink, cyan, lilac, muted = '#edf6ff','#59e8db','#b1a2ff','#a2b5cf'
fig = plt.figure(figsize=(14,9),facecolor='#080e1b')


def label(x,y,s,size=11,color=ink,weight='normal'):
    fig.text(x,y,s,fontsize=size,color=color,weight=weight)


def rock_map(x,y,title,values,ticks,palette,wells=False):
    label(x,y+.258,title,13,ink,'bold')
    ax = fig.add_axes([x,y,.226,.242])
    cmap = LinearSegmentedColormap.from_list(title,palette)
    im = ax.imshow(np.array(values).reshape(15,21),vmin=ticks[0],vmax=ticks[-1],
                   cmap=cmap,interpolation='nearest',aspect='equal')
    ax.set_axis_off()
    if wells:
        for i,name in zip(d['wells'],['I1','I2','P1','P2']):
            ax.text(i%21,i//21,name,ha='center',va='center',color='white',fontsize=8,
                    fontweight='bold',bbox=dict(boxstyle='circle,pad=.35',fc='#0b1830',ec='white'))
    cb = fig.colorbar(im,cax=fig.add_axes([x+.006,y-.021,.214,.009]),orientation='horizontal',ticks=ticks)
    cb.ax.tick_params(labelsize=9,length=0,colors=muted)
    cb.outline.set_visible(False)


# Fine contours are a decorative header element, independent of the grid maps.
motif = fig.add_axes([.72,.86,.27,.136])
u = np.linspace(0,1,220)
for i in range(20):
    motif.plot(u,.25+.023*i+.18*np.sin(2*np.pi*u+.09*i),color=lilac if i>9 else cyan,alpha=.42,lw=.65)
motif.set_axis_off()
motif.set(xlim=(0,1),ylim=(0,1))
label(.044,.932,'FloodPlan',27,ink,'bold')
label(.238,.937,'Waterflood planning   /   Directional flow',17,cyan)
label(.045,.888,'SYNTHETIC CASE     /     315 CELLS     /     2 INJECTORS     /     2 PRODUCERS     /     1,080 DAYS',10,muted,'bold')
for x,a,b in [(.045,'Selected injection',f"{best['rate']} m³/day"),(.295,'North / south',f"{best['north']:.0%} / {1-best['north']:.0%}"),
              (.545,'Peak cell pressure',f"{z['peak']:.2f} bar"),(.795,'Oil recovery',f"{z['rf']:.2%}")]:
    label(x,.827,a,11,muted)
    label(x,.779,b,20,ink,'bold')

rocks=['#182649','#394d98','#3e9dc2','#53e2cb','#ffdc85']
sw=['#201949','#52358b','#3668be','#139eae','#65f4db']
rock_map(.045,.438,'East–west Kx  /  mD',d['kx'],[0,200,400,650],rocks)
rock_map(.385,.438,'North–south Ky  /  mD',d['ky'],[0,200,400,650],rocks)
rock_map(.725,.438,'Porosity  /  %',100*np.array(d['phi']),[12,16,20,26],rocks)
rock_map(.045,.099,'Final water saturation  /  %',100*np.array(z['sw']),[20,40,60,80],sw,True)
label(.385,.357,'Oil rate  /  reservoir m³ per day',13,ink,'bold')
ax = fig.add_axes([.416,.105,.532,.22],facecolor='#101c30')
for m,color,style in [(best,cyan,'-'),(base,lilac,'--')]:
    ax.plot([r['day'] for r in m['rows'][1:]],[r['qo'] for r in m['rows'][1:]],style,color=color,
            lw=2.5,label=f"{m['rate']} m³/day  ·  {m['north']:.0%} north")
ax.set(xticks=[0,270,540,810,1080],xlim=(0,1080),ylim=(0,450))
ax.grid(axis='y',color='#293951')
for sp in ax.spines.values():
    sp.set_visible(False)
ax.tick_params(colors=ink,length=0,pad=7)
ax.legend(labelcolor=ink,frameon=False,loc='upper right',fontsize=10)
ax.set_xlabel('Days',color=ink)
label(.045,.015,f"{len(valid)} of {len(d['models'])} plans passed the illustrative 350-bar screen.    /    Best discounted operating margin of the feasible plans under the reference assumptions.",10,cyan)
fig.savefig(root/'FloodPlan_preview.png',dpi=135)
