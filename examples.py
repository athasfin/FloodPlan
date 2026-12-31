"""Generate known-answer examples independently of the inverse oil solver."""
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parent
import csv


def sample(name,**cols):
    folder=ROOT/'samples'
    folder.mkdir(exist_ok=True)
    with (folder/name).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(cols)
        w.writerows(zip(*cols.values()))


def generate():
    t=30*np.arange(25)
    u=t/t[-1]
    dp=60*u
    p=300-dp
    bo=1.25-.03*u
    bg=.004*300/p
    rs=120-30*u
    bw=np.full_like(u,1.02)
    wi=8000*u**1.3
    wp=3000*u**2
    # Initial oil 300,000 Sm³, m=.10. Linear pressure decline, J=.5.
    influx=.5*dp*t/2
    expansion=(bo-1.25+30*u*bg+.10*1.25*(300/p-1)+
               (1.10*1.25/.8)*(.00004+.2*.00003)*dp)
    no=(300000*expansion+influx+(wi-wp)*bw)/(bo+(125-rs)*bg)
    sample('oil.csv',day=t,p=p,bo=bo,bg=bg,rs=rs,bw=bw,np_o=no,gp=no*125,
           wp=wp,wi=wi,gi=u*0,we=influx)
    sample('gas.csv',day=t,bg=bg,gp=2e7*(1-bg[0]/bg),wp=u*0,bw=bw)
    qi=np.where(t==0,0,300+20*np.sin(t/60))
    bhp=p+qi*np.where(t<=360,.08,.12)
    qo=200*np.exp(-u)
    sample('wells.csv',day=t,qi=qi,bhp=bhp,pavg=p,qo=qo,qw=qo*(.04+u**3))


if __name__=='__main__':
    generate()
