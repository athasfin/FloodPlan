"""Read the frozen test scores, maps and time series without running training."""
import csv
import json
from .model import OUT
from .generate import DATES


def bundle():
    def read(name):
        return json.loads((OUT/name).read_text())
    result = dict(scores=read("scores.json"), frames=read("layer4.json"),
                  dates=DATES, cases={}, timings=read("timing.json"))
    for key in result["frames"]:
        result["cases"][key] = dict(series=[],spatial=[])
    with (OUT/"holdout.csv").open() as f:
        for row in csv.DictReader(f):
            result["cases"][row["id"]]["series"].append([
                round(float(row[name]),6) for name in ("oil_ref","oil_ml","oil_proxy",
                                                       "bar_ref","bar_ml","bar_proxy")])
    with (OUT/"spatial.csv").open() as f:
        for row in csv.DictReader(f):
            result["cases"][row["id"]]["spatial"].append(
                [float(row[name]) for name in ("sw_mae","bar_mae")])
    return result
