"""Empirical petroleum exceedance forecasts and whole-history Monte Carlo."""
from pathlib import Path
import csv
import json
import re

import numpy as np
from floodplan.sim.egg import PV, RATE
from .run import CACHE, REVISION

OUT = Path(__file__).resolve().parents[1]/"results"/"ensemble"
DAYS = np.arange(30, 3601, 30)
FINE = [0, 49, 99]
SEED = 20270101
DRAWS = 50000
OOIP = 18553 * PV * .9
FIELDS = ["oil_rm3", "water_rm3", "oil_rate_rm3d", "pressure_bar",
          "max_injector_bhp_bar", "recovery_pct", "interval_water_cut_pct"]
BASE = ["id", "day", *FIELDS[:5]]
AUDIT = ["id", "source_sha256", "active_permeability_sha256",
         "max_balance_rm3", "max_residual_rm3d"]
LEVELS = [.1,.5,.9]
LABELS = ["p90","p50","p10"]


def validate(data, audit, ids):
    if data.shape != (len(ids),120,6) or not np.isfinite(data).all():
        raise ValueError("Incomplete or non-finite series")
    if not np.all(data[:,:,0] == DAYS):
        raise ValueError("Report dates")
    if [int(row[0]) for row in audit] != ids:
        raise ValueError("Missing or repeated realization ID")
    for col in (1,2):
        codes = {row[col] for row in audit}
        if len(codes) != len(ids) or not all(re.fullmatch("[a-f0-9]{64}", v) for v in codes):
            raise ValueError("Missing or duplicate permeability fingerprints")
    err = np.array([row[3:] for row in audit], float)
    if not ((err >= 0) & (err < 1e-5)).all():
        raise ValueError("Conservation gate")
    _, oil, water, rate, pressure, bhp = data.transpose(2,0,1)
    if np.max(np.abs(oil+water-DAYS*8*RATE)) > 1.1e-5:
        raise ValueError("Field volume mismatch")
    if (np.diff(data[:,:,1:3], axis=1, prepend=0).min() < -1e-6 or
            oil.max() > OOIP or rate.min() < 0 or rate.max() > RATE*8+1e-6
            or pressure.min() <= 0 or bhp.min() <= 395):
        raise ValueError("Nonphysical report")


def metrics(data):
    oil, water = data[:,:,1], data[:,:,2]
    cut = 100*np.diff(water, axis=1, prepend=0)/(30*8*RATE)
    return np.dstack((data[:,:,1:], oil*(100/OOIP), cut))


def forecasts(values, draws=DRAWS, seed=SEED):
    """Draw complete trajectories with replacement, preserving temporal dependence."""
    n = len(values)
    rng = np.random.default_rng(seed)
    picks = rng.integers(n, size=draws)
    counts = np.bincount(picks, minlength=n)
    # Reuse the same IDs for all metrics and times. Compute quantiles by rank
    # without expanding an array of 50,000 x 120 x 7 floats.
    order = values.argsort(axis=0)
    sorted_values = np.take_along_axis(values, order, axis=0)
    cumulative = counts[order].cumsum(axis=0)
    def at(rank):
        index = (cumulative <= rank).sum(axis=0)
        return np.take_along_axis(sorted_values, index[None], axis=0)[0]
    sampled = []
    for level in LEVELS:
        rank = level*(draws-1)
        lo = at(int(rank))
        sampled.append(lo+(at(int(np.ceil(rank)))-lo)*(rank % 1))
    exact = np.quantile(values, LEVELS, axis=0, method="linear")
    return exact, np.array(sampled), counts


def write_table(name, fields, rows):
    with (OUT/name).open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def ingest(ids, prefix):
    audit, data = [], []
    for i in ids:
        path = CACHE/f"{prefix}{i:02}.csv"
        audit.append(path.read_text().splitlines()[0].split(","))
        data.append(np.loadtxt(path, skiprows=1, delimiter=","))
    data = np.stack(data)
    validate(data, audit, ids)
    return data, audit


def archive(ids, prefix, data, audit):
    write_table(prefix+"_audit.csv", AUDIT, audit)
    write_table(prefix+"_history.csv", BASE,
                ([i, int(row[0]), *(f"{v:.6f}" for v in row[1:])]
                 for i, case in zip(ids, data) for row in case))


def read(ids, prefix):
    with (OUT/(prefix+"_audit.csv")).open() as f:
        audit = list(csv.reader(f))[1:]
    table = np.loadtxt(OUT/(prefix+"_history.csv"), delimiter=",", skiprows=1)
    if not np.array_equal(table[:,0], np.repeat(ids,120)):
        raise ValueError("History ID mismatch")
    data = table[:,1:].reshape(len(ids),120,6)
    validate(data, audit, ids)
    return data, audit


def summarize(data, audit, fine, fine_audit):
    for i, row in zip(FINE, fine_audit):
        if row[:3] != audit[i][:3]:
            raise ValueError("Refinement grid mismatch")
    values = metrics(data)
    exact, mc, counts = forecasts(values)
    diff = abs(data[FINE,-1,1]/fine[:,-1,1]-1)*100
    if diff.max() > 1:
        raise ValueError("Time refinement exceeds 1% for endpoint oil")
    if counts.min() == 0 or counts.sum() != DRAWS:
        raise ValueError("Incomplete Monte Carlo")
    end = values[:,-1,0]
    cdf_error = abs(counts[end.argsort()].cumsum()/DRAWS-np.arange(1,101)/100).max()
    if cdf_error > .01:
        raise ValueError("Monte Carlo endpoint CDF deviation above one percentage point")
    bootstrap = np.random.default_rng(SEED+1).choice(end, size=(5000,100))
    bands = np.quantile(np.quantile(bootstrap, LEVELS, axis=1), [.025,.975], axis=1)
    summary = dict(source_revision=REVISION, members=len(data), reports=len(DAYS),
                   draws=DRAWS, seed=SEED, ooip_rm3=OOIP,
                   max_balance_rm3=max(float(r[3]) for r in audit),
                   max_residual_rm3d=max(float(r[4]) for r in audit),
                   fine_oil_change_abs_pct=dict(zip(map(str,FINE),diff.tolist())),
                   mc_endpoint_cdf_max_error=float(cdf_error),
                   bootstrap_oil_95_rm3=dict(zip(LABELS,bands.T.round(3).tolist())),
                   endpoint_oil_rm3=dict(zip(LABELS,exact[:,-1,0].round(3).tolist())),
                   mc_endpoint_oil_rm3=dict(zip(LABELS,mc[:,-1,0].round(3).tolist())))
    return summary, exact, mc, counts


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    ids = list(range(100))
    data, audit = ingest(ids,"case")
    fine, checks = ingest(FINE,"fine")
    summary, exact, mc, counts = summarize(data,audit,fine,checks)
    archive(ids,"case",data,audit)
    archive(FINE,"fine",fine,checks)
    write_table("draw_counts.csv", ["id","draws"], enumerate(counts))
    write_table("forecast.csv", ["day","metric",*LABELS,*["mc_"+s for s in LABELS]],
                ([day, name, *(f"{v:.6f}" for v in np.r_[exact[:,t,j],mc[:,t,j]])]
                 for t,day in enumerate(DAYS) for j,name in enumerate(FIELDS)))
    text = json.dumps(summary,indent=2,allow_nan=False)
    (OUT/"summary.json").write_text(text+"\n")
    print(text)


if __name__ == "__main__":
    build()


def bundle():
    data, audit = read(list(range(100)), "case")
    fine, checks = read(FINE, "fine")
    summary, exact, mc, counts = summarize(data, audit, fine, checks)
    if json.loads((OUT/"summary.json").read_text()) != summary:
        raise ValueError("Stale uncertainty report")
    # Read the published decimal values to avoid a second, inconsistent rounding.
    with (OUT/"forecast.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    if [(int(r[0]),r[1]) for r in rows] != [(d,m) for d in DAYS for m in FIELDS]:
        raise ValueError("Unexpected forecast order")
    columns = np.array([r[2:] for r in rows],float).T.reshape(6,120,len(FIELDS))
    if not np.allclose(columns,np.concatenate([exact,mc]),rtol=0,atol=5.01e-7):
        raise ValueError("Stale forecast")
    return dict(fields=FIELDS, exact=columns[:3].tolist(), mc=columns[3:].tolist(),
                members=metrics(data).round(6).tolist(), counts=counts.tolist(),
                summary=summary)
