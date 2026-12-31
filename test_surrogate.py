"""Offline independent checks of the frozen split, weights and simulator comparisons."""
import base64
import json
import unittest
import numpy as np

from ensemble.forecast import read
from floodplan.surrogate.generate import TRAIN, CAL, TEST, DATES
from floodplan.surrogate.model import OUT, load, curves_from, correct, N
from floodplan.surrogate.train import radius


def table(name):
    return np.genfromtxt(OUT/name, delimiter=",", names=True)


class SurrogateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scores = json.loads((OUT/"scores.json").read_text())
        cls.rows = table("holdout.csv").reshape(20,120)

    def test_no_group_overlap(self):
        split = json.loads((OUT/"split.json").read_text())
        self.assertEqual(sorted(sum(split.values(),[])),list(range(100)))
        self.assertEqual([len(TRAIN),len(CAL),len(TEST)],[60,20,20])
        for label,ids in zip(["fit","calibration","test"],[TRAIN,CAL,TEST]):
            np.testing.assert_array_equal(split[label],ids)
        np.testing.assert_array_equal(self.rows["id"],np.tile(TEST[:,None],(1,120)))
        np.testing.assert_array_equal(self.rows["day"],np.tile(np.arange(30,3601,30),(20,1)))

    def test_replay_weights(self):
        r = self.rows
        x = np.stack([r["oil_proxy"],r["bar_proxy"]],axis=2)
        expected = curves_from(load(),x)
        np.testing.assert_allclose(expected[:,:,0],r["oil_ml"],rtol=0,atol=1e-6)
        np.testing.assert_allclose(expected[:,:,1],r["bar_ml"],rtol=0,atol=1e-7)
        for name in ("oil_ml","water_ml"):
            self.assertGreaterEqual(np.diff(r[name],axis=1,prepend=0).min(),-1e-6)
        np.testing.assert_allclose(r["oil_ml"]+r["water_ml"],636*r["day"],atol=1e-6,rtol=0)

    def test_check_against_egg_records(self):
        r = self.rows
        records = read(list(range(100)),"case")[0]
        for key,col in [("oil_ref",1),("bar_ref",4)]:
            np.testing.assert_array_equal(records[TEST,:,col],r[key])
        for key,oil,bar in [("proxy",r["oil_proxy"],r["bar_proxy"]),
                            ("surrogate",r["oil_ml"],r["bar_ml"]),
                            ("train_mean",records[TRAIN,:,1].mean(0)[None,:],
                             records[TRAIN,:,4].mean(0)[None,:])]:
            score = self.scores[key]
            e = abs(r["oil_ref"]-oil)
            self.assertAlmostEqual(e.mean(),score["oil_mae_rm3"])
            self.assertAlmostEqual(e[:,-1].mean(),score["final_mae_rm3"])
            self.assertAlmostEqual(abs(r["bar_ref"]-bar).mean(),score["pressure_mae_bar"])
            self.assertAlmostEqual(100*(e[:,-1]/r["oil_ref"][:,-1]).mean(),score["final_mape_pct"])
            def bt(a):
                return 30*(1+(np.diff(a,axis=1,prepend=0)<.99*19080).argmax(1))
            self.assertAlmostEqual(abs(bt(oil)-bt(r["oil_ref"])).mean(),score["breakthrough_mae_days"])
        for metric in ("oil_mae_rm3","final_mae_rm3","pressure_mae_bar","breakthrough_mae_days",
                       "sw_mae","cell_pressure_mae_bar"):
            self.assertLess(self.scores["surrogate"][metric],self.scores["proxy"][metric])

    def test_calibration(self):
        c = table("calibration.csv")
        np.testing.assert_array_equal(c["id"],CAL)
        np.testing.assert_array_equal(c["oil_ref"],read(list(range(100)),"case")[0][CAL,-1,1])
        width = radius(c["oil_ref"],c["oil_ml"])
        self.assertEqual(width,sorted(abs(c["oil_ref"]-c["oil_ml"]))[18])
        self.assertAlmostEqual(width,self.scores["interval_half_width_rm3"])
        r = self.rows[:,-1]
        self.assertEqual(int((abs(r["oil_ref"]-r["oil_ml"])<=width).sum()),self.scores["covered"])

    def test_maps_and_dates(self):
        grid = table("spatial.csv")
        np.testing.assert_array_equal(grid["day"],np.tile(DATES,20))
        np.testing.assert_array_equal(grid["id"],np.repeat(TEST,4))
        self.assertAlmostEqual(grid["sw_mae"].mean(),self.scores["surrogate"]["sw_mae"])
        self.assertAlmostEqual(grid["bar_mae"].mean(),self.scores["surrogate"]["cell_pressure_mae_bar"])
        self.assertLess(self.scores["storage_max_rm3"],1e-5)
        images = json.loads((OUT/"layer4.json").read_text())
        self.assertEqual(set(map(int,images)),set(TEST))
        for case in images.values():
            self.assertEqual(len(case),4)
            for pair in case:
                self.assertEqual(len(pair),2)
                for lo,hi,payload in pair:
                    self.assertLess(lo,hi)
                    a = np.frombuffer(base64.b64decode(payload,validate=True),dtype=np.uint8)
                    self.assertEqual(a.size,7200)
                    np.testing.assert_array_equal(a[:3600]==255,a[3600:]==255)

    def test_reject_nan(self):
        with self.assertRaises(ValueError):
            correct(load(),np.full((120,2),np.nan),np.zeros((4,2,N)),np.zeros(N))

    def test_paired_timings(self):
        t = json.loads((OUT/"timing.json").read_text())
        self.assertEqual(sorted(r["id"] for r in t["rows"]),sorted(TEST[:3]))
        ratios = [r["full_s"]/np.median(r["hybrid_s"]) for r in t["rows"]]
        self.assertAlmostEqual(np.median(ratios),t["median_speedup"])
