"""Offline regressions for the derived Volve data and chronological backtest."""
import json
import unittest
import numpy as np
from floodplan.volve.study import analyze, read, backtest, OUT


class VolveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field,cls.f,cls.s=analyze()

    def test_daily_monthly(self):
        a=json.loads((OUT/"audit.json").read_text())
        self.assertEqual(a["daily"],15634)
        self.assertEqual(a["matched"],dict(oil=311,gas=311,water=311,injected=200))
        self.assertEqual(a["missing_vs_zero"],[["2008-03","15/9-F-4","injected",0]])
        self.assertLess(max(a["max_error"].values()),.01)
        self.assertEqual(a["counts"]["missing_injection"],782)
        self.assertEqual(a["counts"]["injection_bhp"],0)

    def test_role_switch(self):
        records=read("well_months.csv")
        self.assertEqual(len(set((r["month"],r["well"]) for r in records)),526)
        self.assertEqual(len(set(r["well"] for r in records)),7)
        f5=[r for r in records if r["well"]=="15/9-F-5"]
        self.assertEqual(max(r["month"] for r in f5 if float(r["injected"] or 0)>0),"2016-04")
        self.assertEqual(min(r["month"] for r in f5 if float(r["oil"] or 0)>0),"2016-04")
        self.assertIsNone(self.field[0]["injected"])
        self.assertEqual(self.field[1]["injected"],0.)

    def test_totals(self):
        t=self.s["total"]
        for k,v in dict(oil=10037080.61,gas=1475370435.94,water=15318578.35,
                        injected=30330133.531098,f4=16240727.041628,f5=14089406.48947,
                        nod_oil=10069554,nod_gas=1449491000).items():
            self.assertAlmostEqual(t[k],v,delta=.001)
        self.assertEqual(self.s["external"]["oil"]["largest"],"2009-07")
        self.assertEqual(len(self.field),104)
        for r in self.field:
            self.assertAlmostEqual(r["wor"]*r["oil"],r["water"])
            self.assertAlmostEqual(r["water_cut"],r["wor"]/(1+r["wor"]))
            self.assertAlmostEqual(r["injected"] or 0,(r["f4"] or 0)+(r["f5"] or 0))

    def test_forecast_is_past_only(self):
        self.assertEqual(len(self.f),195)
        self.assertEqual((self.f[0]["month"],self.f[-1]["month"]),("2011-04","2016-08"))
        edited=[dict(r) for r in self.field]
        for r in edited[38:]:
            r["oil"]*=2
        f=backtest(edited)
        self.assertNotEqual(self.f[0]["observed"],f[0]["observed"])
        for i in range(3):
            for key in ("ridge","production_only","persistence"):
                self.assertAlmostEqual(f[i][key],self.f[i][key])

    def test_scores(self):
        stored=read("forecasts.csv")
        self.assertEqual(len(stored),len(self.f))
        for row,item in zip(stored,self.f):
            self.assertEqual((row["month"],row["stream"]),(item["month"],item["stream"]))
            for k in ("ridge","persistence","production_only","observed"):
                self.assertAlmostEqual(float(row[k]),item[k],places=5)
        for name,r in self.s["mae"].items():
            self.assertEqual(min(r,key=r.get),"ridge" if name=="injected" else "persistence")
