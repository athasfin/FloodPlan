"""Physical invariants, limiting cases and repeatability."""
import unittest
import numpy as np
from floodplan.sim import (N, NX, NY, PV, OOIP, INJ, PRO, SWI, Plan, simulate,
                       pressure, fluid, DARCY, DX, H)
from build import OUT, value
import json


class Checks(unittest.TestCase):
    def test_linear_darcy(self):
        # Exact discrete solution for uniform permeability and a linear x gradient.
        # Choose the same potential on the two producer cells.
        x = np.arange(N)%NX
        sw = np.full(N, SWI)
        source = np.zeros(N)
        t = DARCY*H*100*.85/3
        source[x==0]=t
        source[x==NX-1]=-t
        p,_,_=pressure(sw,source,np.full(N,100.))
        np.testing.assert_allclose(p,200+19-x,atol=1e-9,rtol=0)

    def test_corey(self):
        x=np.linspace(.2,.8,10001)
        m,f=fluid(x)
        self.assertTrue(np.all(m>0))
        self.assertAlmostEqual(f[0],0)
        self.assertAlmostEqual(f[-1],1)
        self.assertTrue(np.max(np.diff(f)/np.diff(x))<4)

    def test_symmetry(self):
        a=simulate(Plan(300,.5),periods=4,k=np.full(N,150.))[-1]
        for v in ('p','sw'):
            z=a[v].reshape(NY,NX)
            np.testing.assert_allclose(z,z[::-1],atol=1e-9)

    def test_invalid(self):
        for p in [Plan(0,.5),Plan(200,-.1)]:
            with self.assertRaises(ValueError):
                simulate(p)

    def test_grid_of_plans(self):
        data=json.loads((OUT/'data.json').read_text())
        self.assertEqual(len(data['models']),35)
        for model in data['models']:
            self.assertEqual(len(model['rows']),37)
            last=0
            for r in model['rows']:
                self.assertLessEqual(r['error'],1e-6)
                self.assertAlmostEqual(r['oil']+r['water'],r['injected'],places=6)
                self.assertAlmostEqual(r['oil'],r['stored'],places=6)
                self.assertGreaterEqual(r['oil'],last)
                self.assertLessEqual(r['rf'],.750001)
                self.assertTrue(.199999<=min(r['sw'])<=max(r['sw'])<=.800001)
                self.assertGreaterEqual(min(r['p']),200)
                last=r['oil']
        base=data['models'][data['base']]
        self.assertEqual((base['rate'],base['north']),(300,.5))

    def test_time_refinement(self):
        for plan in (Plan(300,.5),Plan(400,.5),Plan(500,.7)):
            a=simulate(plan)
            b=simulate(plan,refresh=5,cfl=.325,startup=.25)
            print(plan, 'coarse/fine oil',round(a[-1]['oil'],2),round(b[-1]['oil'],2),
                  'peak',round(a[-1]['peak'],2),round(b[-1]['peak'],2),
                  'discounted margins',round(value(a)),round(value(b)))
            self.assertLess(abs(a[-1]['oil']/b[-1]['oil']-1),.02)
            self.assertLess(abs(a[-1]['peak']-b[-1]['peak']),5)


if __name__=='__main__':
    unittest.main(verbosity=2)
