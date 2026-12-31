"""Discount operating cash flows at the end of each reporting period."""
def value(records, price=300, injection=9, disposal=12, discount=.1):
    if min(price, injection, disposal, discount)<0:
        raise ValueError('Nonnegative values required')
    total=0.
    for a,b in zip(records, records[1:]):
        cash=(price*(b['oil']-a['oil'])-injection*(b['injected']-a['injected'])
              -disposal*(b['water']-a['water']))
        total+=cash/(1+discount)**(b['day']/365)
    return total
