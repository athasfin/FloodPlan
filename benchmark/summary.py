"""Extract field and well summaries from binary OPM reports."""
import sys
import numpy as np
from resdata.summary import Summary
s=Summary(sys.argv[1])
keys=['FOPT','FWPT','FWIT','FOPR','FWPR','FWIR','FPR']+['WBHP:INJECT'+str(i) for i in range(1,9)]+['WOPR:PROD'+str(i) for i in range(1,5)]
a=np.array([s.days]+[s.numpy_vector(k) for k in keys]).T
np.savetxt("summary.csv", a, delimiter=",", fmt="%.8g")
print('SUMMARY',a.shape)
for t in range(30,3601,30):
    x=a[np.isclose(a[:,0],t)]
    if not len(x):
        raise ValueError(t)
    print('ROW',' '.join(f'{v:.8g}' for v in x[-1]))
