"""Validation regression tests using the archived output, without network access."""
import json
import unittest
import numpy as np
from benchmark.score import check, breakthrough, load, report, OUT
from benchmark.planning import deck, CASES
from floodplan.sim.egg import phases, read_grid
from floodplan.sim import pressure, RockGrid, N, INJ, DARCY, H, LEFT, RIGHT, fluid


class BenchmarkTests(unittest.TestCase):
    def test_phase_table(self):
        sw = np.linspace(.1,.9,50001)
        w,o = phases(sw)
        self.assertGreater(min(w+o),0)
        self.assertTrue((np.diff(w)>=0).all() and (np.diff(o)<=0).all())
        self.assertLess(max(np.diff(w/(w+o))/np.diff(sw)),6)
        self.assertAlmostEqual(w[0],0)
        self.assertAlmostEqual(o[-1],0)

    def test_upstream_flux(self):
        src = np.zeros(N)
        src[INJ] = [240,160]
        sw = np.linspace(.2,.8,N)
        rock = RockGrid(140,140,.2)
        p,q,_ = pressure(sw,src,rock)
        up = np.where(q>0,LEFT,RIGHT)
        expected = 140*H*DARCY*fluid(sw)[0][up]*(p[LEFT]-p[RIGHT])
        np.testing.assert_allclose(q,expected,rtol=0,atol=1e-9)

    def test_deck(self):
        data = deck(400,60)
        self.assertIn("'RATE' 240.0",data)
        self.assertIn("'RATE' 160.0",data)
        self.assertEqual(data.count("'BHP'"),2)

    def test_bad_report(self):
        for mutation in (np.nan,-1,30):
            a=load('egg_opm.csv')
            a[1,0]=mutation
            with self.assertRaises(ValueError):
                check(a,120,20)
        with self.assertRaises(ValueError):
            breakthrough(np.array([[30,50,0],[60,100,0]]))

    def test_egg_mass_and_dates(self):
        for name in ['egg_floodplan.csv','egg_fine.csv']:
            a=load(name)
            check(a,120,20)
            self.assertLess(np.max(abs(a[:,1]+a[:,2]-a[:,3])),1e-5)
            self.assertLess(np.max(abs(a[:,16:].sum(axis=1)-a[:,4])),1e-6)
            self.assertLess(np.max(a[:,8:16]),420)
        for r in json.loads((OUT/'balance.json').read_text()).values():
            self.assertLess(r['max_phase_residual_m3'],1e-5)
            self.assertLess(r['max_local_flow_error_m3d'],1e-7)

    def test_recompute_scores(self):
        scores=report()
        self.assertEqual(len(scores),len(CASES)+2)
        cached=json.loads((OUT/'scores.json').read_text())
        for name,group in scores.items():
            for metric,row in group.items():
                with self.subTest(name=name,metric=metric):
                    self.assertAlmostEqual(row['value'],cached[name][metric]['value'],places=7)
                    self.assertTrue(row['passed'])

    def test_comparison_matches_planning_data(self):
        a=load('plans_floodplan.csv')
        b=load('plans_opm.csv')
        models=json.loads((OUT.parent/'data.json').read_text())['models']
        for case,x,y,m in zip(CASES,np.split(a,35),np.split(b,35),models,strict=True):
            self.assertEqual(case,(m['rate'],round(m['north']*100)))
            ref=[[r[k] for k in ['day','oil','water','injected','peak']] for r in m['rows'][1:]]
            np.testing.assert_allclose(x[:,2:],ref,rtol=1e-8,atol=1e-6)
            self.assertEqual(x[-1,-1]<=350,y[-1,-1]<=350)
        self.assertGreater(a[(a[:,0]==400)&(a[:,1]==60)][-1,-1],350)
