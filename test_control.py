"""Independent checks of the economics, solver controls and locked policy."""
import json
import unittest
import numpy as np
from ensemble.forecast import read
from floodplan.opt.experiment import schedule, BLOCKS
from floodplan.opt.control import (OUT, BASE, TRAIN, CAL, TEST, fit, predict, warp,
                                   candidates, stats, cash, load_data)
from floodplan.opt.report import evaluate
from floodplan.sim.egg import Egg


class ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = np.loadtxt(OUT/"baseline_ml.csv",delimiter=",")
        cls.w = np.loadtxt(OUT/"weights.csv",delimiter=",")
        cls.u = np.loadtxt(OUT/"chosen.txt")
        cls.ref = read(list(range(100)),"case")[0][:,:,1]

    def test_inputs(self):
        for u in ([1,1], [.5,1,1], [1,1,np.nan], [1.2,1.2,1.2]):
            with self.assertRaises(ValueError):
                schedule(u)
        with self.assertRaises(ValueError):
            Egg.simulate(None, rates=[-1])
        q = schedule(self.u)
        self.assertAlmostEqual(q[23],95.4)
        self.assertAlmostEqual(q[24],51.675)

    def test_cash_and_tail(self):
        step = np.arange(1,121)
        np.testing.assert_allclose(cash(step*19080,BASE),-20+
            np.cumsum(291*19080*1.1**(-30*step/365))/1e6)
        np.testing.assert_allclose(stats(np.arange(10)),[4.5,.5,2.5])
        self.assertTrue(np.all(cash(step*0.,BASE)<-20))

    def test_fit_excludes_held_out(self):
        r = load_data("random",range(100))
        r[np.r_[CAL,TEST]] = np.nan
        np.testing.assert_allclose(self.w,fit(self.base,r),atol=1e-6)

    def test_grid_maximum(self):
        grid = np.loadtxt(OUT/"ranking.csv",delimiter=",",skiprows=1)
        self.assertEqual(len(grid),1291)
        np.testing.assert_allclose(grid[:,:3],candidates())
        for i in (3,4,5):
            np.testing.assert_allclose(grid[grid[:,i].argmax(),:3],self.u)
        self.assertAlmostEqual(grid[:,5].max(),json.loads((OUT/"search.json").read_text())["de_score"])
        # Reprice every feasible plan directly from 30-day increments.
        for row in grid:
            u = row[:3]
            oil = predict(self.base[TRAIN],self.w,u)
            volume = 19080*np.repeat(u,BLOCKS)
            prod = np.diff(oil,axis=1,prepend=0)
            self.assertTrue(np.all((prod>=-1e-6)&(prod<=volume+1e-6)))
            net = (312*prod-21*volume)/1e6
            npvs = (net/1.1**(np.arange(1,121)*30/365)).sum(1)-20
            self.assertAlmostEqual(row[5],.5*(npvs.mean()+np.sort(npvs)[:12].mean()),places=6)

    def test_static_recovery(self):
        np.testing.assert_allclose(warp(self.base,BASE),self.base)
        np.testing.assert_allclose(predict(self.base,self.w,BASE),self.base,atol=1e-6)

    def test_paired_results(self):
        out,paths = evaluate()
        saved = json.loads((OUT/"report.json").read_text())
        for label in ("base","chosen"):
            actual = np.array([paths[str(i)][label][0][-1] for i in TEST])
            np.testing.assert_allclose(stats(actual),saved[label]["test"],atol=1e-6)
        self.assertEqual(out["wins"],saved["wins"])
        self.assertLess(out["max_balance"],1e-5)
        self.assertLess(out["max_residual"],1e-5)

    def test_calibration_order(self):
        s,_ = evaluate()
        for label,y,p,u in [("baseline",self.ref,self.base,BASE),
                            ("chosen",self.truth(),predict(self.base,self.w,self.u),self.u)]:
            score = np.maximum(abs(y-p).max(1),abs(cash(y,u)-cash(p,u)).max(1)*1000/.3)
            q = sorted(score[CAL])[18]
            self.assertAlmostEqual(q,s[label+"_band"]["oil_half_width"])
            self.assertEqual(int(sum(score[TEST]<=q)),s[label+"_band"]["paths"])

    def truth(self):
        ids = np.sort(np.r_[CAL,TEST])
        y = np.zeros_like(self.base)
        y[ids] = load_data("chosen",ids)[:,7:127]
        return y
