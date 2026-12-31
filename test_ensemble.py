"""Offline checks against all archived cases and an independent direct draw."""
import csv
import json
import unittest
from hashlib import sha256
from unittest.mock import patch
import numpy as np
from ensemble.forecast import (DAYS, DRAWS, FIELDS, FINE, OUT, SEED, forecasts,
                               metrics, read, summarize, validate)
from ensemble.run import grid


class EnsembleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ids = list(range(100))
        cls.data, cls.audit = read(cls.ids, "case")
        cls.fine, cls.checks = read(FINE,"fine")
        cls.results = summarize(cls.data, cls.audit, cls.fine, cls.checks)

    def test_physics_and_provenance(self):
        self.assertEqual(self.data.shape, (100,120,6))
        np.testing.assert_allclose(self.data[:,:,1]+self.data[:,:,2],
                                   np.tile(DAYS*636,(100,1)), atol=1.1e-5, rtol=0)
        self.assertEqual(int((self.data[:,-1,1]>=500000).sum()),72)
        self.assertEqual(json.loads((OUT/"summary.json").read_text()),self.results[0])
        self.assertTrue(max(self.results[0]["fine_oil_change_abs_pct"].values()) < .02)

    def test_defensive_checks(self):
        with self.assertRaises(ValueError):
            grid(b"ACTNUM 0 /",b"")
        wrong = self.data.copy()
        for col, val in [(0,31),(1,0),(2,np.nan),(3,700)]:
            wrong[:] = self.data
            wrong[0,0,col] = val
            with self.assertRaises(ValueError):
                validate(wrong, self.audit, self.ids)
        duplicate = [row[:] for row in self.audit]
        duplicate[0][2] = duplicate[1][2]
        with self.assertRaises(ValueError):
            validate(self.data, duplicate, self.ids)

    def test_mc_explicit_sampling(self):
        _, exact, mc, counts = self.results
        picks = np.random.default_rng(SEED).integers(100,size=DRAWS)
        np.testing.assert_array_equal(np.bincount(picks), counts)
        np.testing.assert_array_equal(np.loadtxt(OUT/"draw_counts.csv",skiprows=1,
                                      delimiter=",")[:,1],counts)
        sample = metrics(self.data)[:,[0,23,119],:]
        np.testing.assert_allclose(mc[:,[0,23,119]],np.percentile(sample[picks],
                                   [10,50,90],axis=0),rtol=0,atol=1e-8)
        np.testing.assert_allclose(exact[:,-1,0],[495038.217,503234.751,508208.102],
                                   atol=.001, rtol=0)
        self.assertTrue(np.all(np.diff(exact,axis=0)>=0))
        self.assertTrue(np.all(np.diff(mc,axis=0)>=0))
        self.assertTrue(np.all(np.diff(exact[:,:,:2],axis=1)>=0))

    def test_copy_and_explicit_tensor(self):
        mask = b"ACTNUM " + b"1 "*25200 + b"/"
        perm = b"PERMX " + b"13.4 "*25200 + b"/"
        direct = perm + b"PERMY " + b"13.4 "*25200 + b"/ PERMZ " + b"1.3 "*25200 + b"/"
        copy = perm + b"COPY PERMX PERMY / PERMX PERMZ / / MULTIPLY PERMZ 0.1 1 60 1 60 1 7 / /"
        with patch("ensemble.run.MASK", sha256(mask).hexdigest()):
            np.testing.assert_allclose(grid(mask,direct)[2],1.3)
            np.testing.assert_allclose(grid(mask,copy)[2],1.34)
            for malformed in (copy.replace(b"0.1",b"0.3"),direct[:-1],
                              direct.replace(b"13.4",b"3.4",1)):
                with self.assertRaises(ValueError):
                    grid(mask,malformed)

    def test_ties_and_seed(self):
        example = np.array([1.,1.,3.,9.,100.])[:,None,None]
        for draws in (1,2,35,100):
            _, mc, counts = forecasts(example,draws=draws,seed=37)
            direct = np.repeat(example[:,0,0],counts)
            np.testing.assert_allclose(mc[:,0,0],np.percentile(direct,[10,50,90]))

    def test_all_reports(self):
        _, exact, mc, _ = self.results
        with (OUT/"forecast.csv").open() as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual([(int(r[0]),r[1]) for r in rows],
                         [(d,m) for d in DAYS for m in FIELDS])
        expected = np.concatenate([exact,mc]).reshape(6,-1).T
        np.testing.assert_allclose(np.array([r[2:] for r in rows],float),
                                   expected,atol=5.01e-7,rtol=0)
