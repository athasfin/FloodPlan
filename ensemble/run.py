"""Run independent 3D waterfloods. Retain only derived histories and provenance."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import sleep
from urllib.request import urlopen

import numpy as np
from floodplan.sim.egg import Egg

REVISION = "dd0c182b067ef8615dd1f5da1c33c77cb09037ca"
ROOT = f"https://raw.githubusercontent.com/equinor/everest-tutorials/{REVISION}/data/egg/flow"
CACHE = Path("private/ensemble")
MASK = "5a2d39b08a69574f77bb29f03c1e4300010754bf43d6fd1cfd4075c2b075c7d6"


def download(path, name):
    dest = CACHE/name
    if not dest.exists():
        for attempt in range(4):
            try:
                with urlopen(f"{ROOT}/{path}", timeout=60) as response:
                    data = response.read(2_000_000)
                dest.write_bytes(data)
                break
            except OSError:
                if attempt == 3:
                    raise
                sleep(2**attempt)
    return dest.read_bytes()


def grid(mask, raw):
    if sha256(b" ".join(mask.split())).hexdigest() != MASK:
        raise ValueError("Active cells differ from Week 3")
    active = np.array(mask.split()[1:-1], int).reshape(7,60,60).astype(bool)
    parts = raw.split(b"/")
    # Some upstream decks encode the same tensor with COPY and MULTIPLY.
    commands = [b" ".join(s.split()) for s in parts[1:]]
    if commands == [b"COPY PERMX PERMY", b"PERMX PERMZ", b"",
                    b"MULTIPLY PERMZ 0.1 1 60 1 60 1 7", b"", b""]:
        key, *values = parts[0].split()
        if key != b"PERMX":
            raise ValueError("Expected PERMX before COPY")
        x = np.array(values, float).reshape(active.shape)
        return active, x, .1*x
    if len(parts) != 4 or parts[-1].strip():
        raise ValueError("Truncated permeability")
    rock = []
    for part, key in zip(parts, (b"PERMX", b"PERMY", b"PERMZ")):
        name, *values = part.split()
        if name != key:
            raise ValueError("Permeability keyword")
        rock.append(np.array(values, float).reshape(active.shape))
    x, y, z = rock
    if not np.array_equal(x, y) or not np.allclose(z, x*.1, atol=.051, rtol=0):
        raise ValueError("Unexpected permeability tensor")
    return active, x, z


def load_rock(index):
    raw = download(f"realizations/realization-{index}/PERM.INC", f"{index}.inc")
    rock = grid((CACHE/"ACTIVE.INC").read_bytes(), raw)
    active, x, z = rock
    fingerprint = sha256(np.stack([x[active],z[active]]).astype("<f8").tobytes()).hexdigest()
    manifest = Path(__file__).resolve().parents[1]/"results/ensemble/case_audit.csv"
    with manifest.open() as f:
        expected = {int(row["id"]): (row["source_sha256"],row["active_permeability_sha256"])
                    for row in csv.DictReader(f)}
    if expected.get(index) != (sha256(raw).hexdigest(),fingerprint):
        raise ValueError(f"Input checksum mismatch for member {index}")
    return rock


def simulate(index, fine=False):
    rock = load_rock(index)
    active, x, z = rock
    raw = (CACHE/f"{index}.inc").read_bytes()
    fingerprint = sha256(np.stack([x[active],z[active]]).astype("<f8").tobytes()).hexdigest()
    model = Egg(grid=rock)
    history, balance, residual = model.simulate(refresh=5 if fine else 10, cfl=.50 if fine else .78)
    if balance >= 1e-5 or residual >= 1e-5 or not np.isfinite(history).all():
        raise ArithmeticError(f"Failed conservation check for {index}: {balance}, {residual}")
    # Oil, produced water, endpoint oil rate, field pressure, highest injector BHP.
    values = np.column_stack((history[:,[0,1,2,4,7]], history[:,8:16].max(axis=1)))
    name = ("fine" if fine else "case")+f"{index:02}"
    header = f"{index},{sha256(raw).hexdigest()},{fingerprint},{balance:.9g},{residual:.9g}"
    np.savetxt(CACHE/f"{name}.csv", values, fmt="%d,%.6f,%.6f,%.6f,%.6f,%.6f",
               header=header, comments="")
    print(name, header, "oil", values[-1,1], flush=True)
    return name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", type=int, nargs="+", default=list(range(100)))
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--fine", action="store_true")
    args = parser.parse_args()
    if not set(args.ids) <= set(range(100)) or len(set(args.ids)) != len(args.ids):
        parser.error("Supply distinct IDs from 0 to 99")
    CACHE.mkdir(parents=True, exist_ok=True)
    download("include/ACTIVE.INC", "ACTIVE.INC")
    with ProcessPoolExecutor(args.workers) as pool:
        futures = [pool.submit(simulate, i, args.fine) for i in args.ids]
        for future in futures:
            future.result()


if __name__ == "__main__":
    main()
