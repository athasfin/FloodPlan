"""Release gates for decision support and previously unchecked input paths."""
import unittest

import numpy as np

from floodplan.mbe import Tank, cole
from floodplan.mbe.diagnostics import hall
from floodplan.opt import value
from floodplan.opt.control import BASE, OUT, candidates, cash
from floodplan.opt.neighbors import NEIGHBORS, compare
from floodplan.sim import Plan, simulate
from floodplan.sim.egg import Egg
from phase1 import ROOT, read


class ReleaseTests(unittest.TestCase):
    def test_bounded_work(self):
        for options in (dict(refresh=1e-20), dict(periods=True), dict(startup=1e-30)):
            with self.assertRaises(ValueError):
                simulate(Plan(300,.5),**options)
        for options in (dict(refresh=1e-20),dict(days=30.),dict(cfl=True)):
            with self.assertRaises(ValueError):
                Egg.simulate(None,**options)

    def test_diagnostics(self):
        with self.assertRaises(ValueError):
            hall([0,1,2],[0,5,5],[0,80,90],[100]*3)
        with self.assertRaises(ValueError):
            cole([1,2,3],[0,3,2],[0]*3,[1]*3)
        data = read(ROOT/"samples/oil.csv")
        data.pop("day")
        with self.assertRaises(ValueError):
            Tank(cw=np.nan).solve(**data)

    def test_economics(self):
        records = simulate(Plan(300,.5),periods=1)
        for bad in ([],records[::-1],records[:1],records+[records[-1]]):
            with self.assertRaises(ValueError):
                value(bad)
        with self.assertRaises(ValueError):
            value(records,disposal=np.nan)
        for oil in (np.zeros(1),np.full(120,np.nan),np.zeros((0,120))):
            with self.assertRaises(ValueError):
                cash(oil,BASE)

    def test_exact_neighborhood(self):
        chosen = np.loadtxt(OUT/"chosen.txt")
        others = [tuple(r) for r in candidates() if abs(abs(r-chosen).sum()-.05)<1e-9]
        self.assertCountEqual(others,NEIGHBORS)
        scores = compare()
        np.testing.assert_allclose([r[5] for r in scores],
                                   [85.767859,85.624760,85.592934],rtol=0,atol=1e-6)
        self.assertEqual([r[6] for r in scores],[20]*3)
