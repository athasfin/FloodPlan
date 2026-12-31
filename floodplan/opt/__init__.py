"""Discount operating cash flows at the end of each reporting period."""
import math


def value(records, price=300, injection=9, disposal=12, discount=.1):
    if len(records)<2:
        raise ValueError("Need at least two reports")
    keys = ("day","oil","water","injected")
    if any(not math.isfinite(r[k]) or r[k]<0 for r in records for k in keys):
        raise ValueError("Invalid time or cumulative volume")
    if any(not math.isfinite(v) or v<0 for v in (price,injection,disposal,discount)):
        raise ValueError('Nonnegative values required')
    total=0.
    for a,b in zip(records, records[1:]):
        if b["day"]<=a["day"] or any(b[k]<a[k] for k in keys[1:]):
            raise ValueError("Require increasing time and nondecreasing cumulative volumes")
        cash=(price*(b['oil']-a['oil'])-injection*(b['injected']-a['injected'])
              -disposal*(b['water']-a['water']))
        total+=cash/(1+discount)**(b['day']/365)
    return total
