"""Week 2 verification. All tolerances are absolute unless specified."""
from io import StringIO
from pathlib import Path
import csv
import unittest
import numpy as np
from floodplan.sim import (RockGrid, REFERENCE, N, NX, NY, H, DARCY, SWI,
                           X_FACE, INJ, PRO, pressure, simulate, Plan, geology)

ROOT = Path(__file__).resolve().parent
INITIAL = np.full(N, SWI)


class DirectionalFlow(unittest.TestCase):
    def test_two_axes_and_closed_sidewalls(self):
        # Superpose two 1D analytical solutions sharing a common pressure at
        # both producers. A north/south pair of sources drains to the centre.
        y, x = np.indices((NY, NX)).reshape(2, -1)
        tx, ty = DARCY*H*.85/3 * np.array([210., 35.])
        source = np.zeros(N)
        source[x==0] += tx
        source[x==20] -= tx
        source[(y==0)|(y==14)] += 2*ty
        source[y==7] -= 4*ty
        p, q, _ = pressure(INITIAL, source, RockGrid(210.,35.,.2))
        target = 200 + 19-x + 2*(abs(y-7)-4)
        np.testing.assert_allclose(p, target, atol=1e-9, rtol=0)
        np.testing.assert_allclose(q[X_FACE], tx, atol=1e-10, rtol=0)
        np.testing.assert_allclose(abs(q[~X_FACE]), 2*ty, atol=1e-10, rtol=0)

    def test_layered_darcy_series_resistance(self):
        # A low-k strip dominates the resistance of the centre-to-centre path.
        k = np.where(np.arange(NX)==7, 2., 180.)
        resistance = 1/(DARCY*H*.85/3*k)
        cumulative = np.r_[0,np.cumsum((resistance[1:]+resistance[:-1])/2)]
        expected = 200+3*(cumulative[19]-cumulative)
        source = np.zeros((NY,NX))
        source[:,0], source[:,-1] = 3, -3
        p,q,_ = pressure(INITIAL,source.ravel(),RockGrid(np.tile(k,NY),50,.23))
        np.testing.assert_allclose(p,np.tile(expected,NY),atol=1e-9,rtol=0)
        np.testing.assert_allclose(q[~X_FACE],0,atol=1e-10)

    def test_inverse_pressure_scaling(self):
        src = np.zeros(N)
        src[INJ] = [220,80]
        sw = np.linspace(.2,.78,N)
        a = pressure(sw,src,REFERENCE)
        b = pressure(sw,src,RockGrid(2*REFERENCE.kx,2*REFERENCE.ky,.33))
        np.testing.assert_allclose(a[0]-200,2*(b[0]-200),atol=1e-9)
        np.testing.assert_allclose(a[1],b[1],atol=1e-9)
        self.assertAlmostEqual(sum(b[2]),300,places=8)

    def test_new_isotropic_path_matches_legacy(self):
        a = simulate(Plan(300,.5), periods=2, k=geology())[-1]
        b = simulate(Plan(300,.5), periods=2, rock=RockGrid(geology(),geology(),.2))[-1]
        for key in ['p','sw','oil','water','peak']:
            np.testing.assert_allclose(a[key],b[key],atol=1e-10,rtol=0)


class Storage(unittest.TestCase):
    def test_one_explicit_step(self):
        # At Swi, fw=0. Only injector cells accumulate water in the first step.
        phi = np.full(N,.22)
        phi[INJ] = [.10,.30]
        grid = RockGrid(90,40,phi)
        r = simulate(Plan(2,.5),rock=grid,refresh=30,startup=30,periods=1)[-1]
        self.assertEqual(r['substeps'],1)
        expected = INITIAL.copy()
        expected[INJ] += 30/np.array([750.,2250.])
        np.testing.assert_allclose(r['sw'],expected,rtol=0,atol=1e-13)
        self.assertAlmostEqual(r['rf'],60/(.8*sum(phi)*7500),places=12)

    def test_local_cfl_and_weighted_storage(self):
        a = RockGrid(110,55,.2)
        phi = a.phi.copy()
        phi[INJ[1]] = .025
        b = RockGrid(110,55,phi)
        control = simulate(Plan(300,.5),periods=2,rock=a)
        trial = simulate(Plan(300,.5),periods=2,rock=b)
        self.assertGreater(trial[-1]['substeps'],control[-1]['substeps'])
        for r in trial:
            stored = sum(7500*p*(s-.2) for p,s in zip(phi,r['sw']))
            self.assertAlmostEqual(stored, r['injected']-r['water'],places=6)
            self.assertAlmostEqual(r['rf'],r['oil']/(.8*7500*sum(phi)),places=10)
            self.assertLess(r['flow_error'],1e-7)
            self.assertLess(r['error'],1e-5)

    def test_independent_input_and_rejections(self):
        a = np.ones(N)
        g = RockGrid(a,120,.23)
        a[:] = 0.
        self.assertEqual(g.kx[0],1.)
        with self.assertRaises(ValueError):
            g.pv[0] = 1
        for args in [(0,100,.2),(100,np.nan,.2),(100,10,20),(100,10,1),
                     (100,10,0),(100,np.inf,.2),(-1,1,.2),(np.ones((NX,NY)),1,.2)]:
            with self.assertRaises(ValueError):
                RockGrid(*args)
        for opts in [dict(k=100,rock=g),dict(startup=0),dict(periods=1.5)]:
            with self.assertRaises(ValueError):
                simulate(Plan(200,.4),**opts)

    def test_csv_roundtrip_and_bad_inputs(self):
        path = ROOT/'samples/rock.csv'
        lines = path.read_text().splitlines()
        grid = RockGrid.read(StringIO('\n'.join(lines[:1]+lines[:0:-1])))
        parsed = RockGrid.from_csv(path)
        for name in ['kx','ky','phi','pv']:
            # Permuting rows must be exact. Recomputed trig/exp values vary by CPU.
            np.testing.assert_array_equal(getattr(grid,name),getattr(parsed,name))
            np.testing.assert_allclose(getattr(grid,name),getattr(REFERENCE,name),
                                       rtol=32*np.finfo(float).eps,atol=0)
        for i,row in enumerate(csv.DictReader(lines)):
            for key,name in [('kx_md','kx'),('ky_md','ky'),('phi','phi')]:
                self.assertEqual(float(row[key]),getattr(grid,name)[i])
        for rows in [lines[:-1],lines+[lines[1]],lines+['99,1,1,1,.2'],
                     lines+['1,1,1,1'],lines[1:],['row,column,phi,kx_md,ky_md']]:
            with self.assertRaises(ValueError):
                RockGrid.read(StringIO('\n'.join(rows)))

    def test_rock_factorial(self):
        with (ROOT/'results/sensitivity.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),8)
        for row in rows:
            self.assertAlmostEqual(float(row['pv_m3']),472500.,places=6)
        for rate in ['300','400']:
            a,b,c,d = [r for r in rows if r['rate']==rate]
            self.assertGreater(float(c['peak_bar']),float(a['peak_bar']))
            self.assertGreater(float(d['oil_m3']),float(c['oil_m3']))
