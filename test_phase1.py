import unittest
import numpy as np
from floodplan.mbe import Tank,cole,aquifer
from floodplan.mbe.diagnostics import hall,chan
from floodplan.sim.analytical import numerical_breakthrough,welge
from floodplan.sim import fluid
from phase1 import ROOT, read


class ClassicalChecks(unittest.TestCase):
    def test_oil_known_answer(self):
        d=read(ROOT/'samples/oil.csv')
        d.pop('day')
        n,a=Tank(gas_cap=.1).solve(**d)
        self.assertAlmostEqual(n,300000,places=6)
        self.assertLess(abs(a['residual']).max(),1e-5)
        self.assertGreater(a['campbell'][-1],n)
        keys=['oil_solution','rock','gas_cap','aquifer','connate_water','injection']
        np.testing.assert_allclose(sum(a[k][1:] for k in keys),1)

    def test_gas(self):
        d=read(ROOT/'samples/gas.csv')
        d.pop('day')
        g=cole(**d)
        self.assertTrue(np.isnan(g[0]))
        np.testing.assert_allclose(g[1:],2e7)

    def test_aquifers(self):
        for method in ['schilthuis','hurst','carter_tracy']:
            a=aquifer([0,30,60],[300,290,280],method,2)
            self.assertTrue(np.all(np.diff(a)>0))
            np.testing.assert_allclose(aquifer([0,30,60],[300]*3,method,1),0)
        self.assertAlmostEqual(aquifer([0,30,60],[300,290,280],'schilthuis',2)[-1],1200)
        self.assertAlmostEqual(aquifer([0,200],[300,290],'carter_tracy',2)[-1],
                               4000/(.5*(np.log(200)+.80907)))
        self.assertRaises(ValueError,aquifer,[0,1],[300,290],'hurst',2)

    def test_hall(self):
        v,h,s=hall([0,2,4,6],[0,5,0,5],[0,105,110,110],[100]*4)
        np.testing.assert_allclose(h,[0,10,10,30])
        self.assertTrue(np.isnan(s[2]))
        self.assertEqual(v[-1],20)

    def test_chan(self):
        w,d=chan([0,1,3,6,7],[1,2,2,0,2],[0,2,6,1,1])
        self.assertTrue(np.isnan(w[3]) and np.isnan(d[4]))
        self.assertAlmostEqual(d[1],1)

    def test_welge(self):
        a=welge(1,1)
        sw=a['shock_sw']
        slope=(fluid(sw+1e-6)[1]-fluid(sw-1e-6)[1])/2e-6
        self.assertAlmostEqual(slope,a['slope'],places=5)
        self.assertAlmostEqual(a['pvi_bt'],.4365304284)
        self.assertAlmostEqual(welge(10,2)['days_bt'],a['pvi_bt']*5)

    def test_refinement(self):
        errors=[]
        for n in (50,100,200,400,800):
            t,e=numerical_breakthrough(n)
            errors.append(abs(t/welge(1,1)['pvi_bt']-1))
            self.assertLess(abs(e),1e-5)
        self.assertTrue(np.all(np.diff(errors)<0))
        self.assertLess(errors[-1],.005)
