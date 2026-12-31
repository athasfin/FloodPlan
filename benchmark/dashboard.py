"""Build the offline and hosted comparison from exactly the same checked CSVs."""
from .score import load, report, breakthrough


def bundle():
    checks = report()
    data = {}
    for key in ('egg','fine','300_50','400_50','400_60'):
        if key in ('egg','fine'):
            a = load('egg_'+('floodplan' if key=='egg' else 'fine')+'.csv')
            b = load('egg_opm.csv')
        else:
            rate,share = map(int,key.split('_'))
            def matching(name):
                x = load(f'plans_{name}.csv')
                return x[(x[:,0]==rate)&(x[:,1]==share),2:]
            a,b = matching('floodplan'),matching('opm')
        data[key] = dict(model=a.round(6).tolist(),opm=b.round(6).tolist(),
                         checks=checks[key],bt=[breakthrough(a),breakthrough(b)])
    return data
