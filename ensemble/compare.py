"""Compare a second forecast workflow artifact against this checkout."""
import argparse
import csv
from io import TextIOWrapper
from zipfile import ZipFile

import numpy as np
from .forecast import OUT, read, validate, FINE


def compare(path):
    with ZipFile(path) as artifact:
        for prefix, ids in [("case",list(range(100))),("fine",FINE)]:
            data, audit = read(ids,prefix)
            with artifact.open(prefix+"_audit.csv") as f:
                new_audit = list(csv.reader(TextIOWrapper(f,encoding="ascii")))[1:]
            if [row[:3] for row in new_audit] != [row[:3] for row in audit]:
                raise ValueError("Input identity mismatch")
            with artifact.open(prefix+"_history.csv") as f:
                table = np.loadtxt(f, delimiter=",", skiprows=1)
            if not np.array_equal(table[:,0],np.repeat(ids,120)):
                raise ValueError("Report ID mismatch")
            rerun = table[:,1:].reshape(data.shape)
            validate(rerun,new_audit,ids)
            np.testing.assert_allclose(data,rerun,rtol=0,atol=1.1e-5)
            print(prefix, "differing values by column", np.count_nonzero(data-rerun,axis=(0,1)))
            print(prefix, "max absolute differences", np.max(abs(data-rerun),axis=(0,1)))
        for name in ("draw_counts.csv","forecast.csv"):
            if artifact.read(name) != (OUT/name).read_bytes():
                raise ValueError(f"{name} differs")
            print(name,"matches byte for byte")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact",help="forecast.zip from the Egg ensemble workflow")
    compare(parser.parse_args().artifact)
