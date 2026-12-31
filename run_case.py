"""Run a custom 21 × 15 grid outside the bundled planning case."""
import argparse
import csv
from pathlib import Path

from floodplan.opt import value
from floodplan.sim import Plan, RockGrid, simulate, SWI

ROOT = Path(__file__).resolve().parent


def run(rock, rate, north):
    rows = simulate(Plan(rate, north), rock=rock)
    history = [{k:v for k,v in r.items() if k not in ('sw','p')} for r in rows]
    cells = [dict(**cell, pore_volume_m3=rock.pv[i],
                  day1080_sw=rows[-1]['sw'][i], day1080_bar=rows[-1]['p'][i])
             for i,cell in enumerate(rock.records())]
    return history, cells, value(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grid', type=Path, default=ROOT/'samples/rock.csv')
    parser.add_argument('--rate', type=float, default=400., help='Total injection, rm³/day')
    parser.add_argument('--north', type=float, default=.60, help='North share, from 0 to 1')
    parser.add_argument('--out', type=Path, default=ROOT/'private/run1')
    args = parser.parse_args()
    rock = RockGrid.from_csv(args.grid)
    history, cells, margin = run(rock, args.rate, args.north)
    args.out.mkdir(parents=True, exist_ok=False)
    for name, records in [('history',history),('final_grid',cells),
                          ('summary',[dict(rate=args.rate,north=args.north,
                                           initial_oil_m3=rock.pv.sum()*(1-SWI),
                                           margin_usd=margin,**history[-1])])]:
        with (args.out/f'{name}.csv').open('x', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    print(f"Oil {history[-1]['oil']:,.1f} rm³ | peak {history[-1]['peak']:.2f} bar | margin USD {margin:,.0f}")
