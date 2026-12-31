// Scalar implicit fractional-flow sweep on the directed total-flux graph.
// The Python wrapper validates dimensions and gives us contiguous arrays.
#include <algorithm>
#include <cmath>
#include <vector>

extern "C" int advance(int n, int months, const int* order, const int* offset,
                       const int* source, const double* weight, const double* out,
                       const double* inj, const double* fw, double* sw, double* storage) {
    constexpr double ds = .8 / 256;
    std::vector<double> last(n), frac(n);
    for (int month = 0; month < months; ++month) {
        for (int half = 0; half < 2; ++half) {
            std::copy(sw, sw+n, last.begin());
            for (int iter = 0; ; ++iter) {
                double err = 0;
                for (int r = 0; r < n; ++r) {
                    int i = order[r];
                    double rhs = last[i] + inj[i];
                    for (int k = offset[i]; k < offset[i+1]; ++k)
                        rhs += weight[k] * frac[source[k]];
                    // Invert S + out*f(S) with monotone linear interpolation.
                    int lo = 0, hi = 256;
                    while (hi-lo>1) {
                        int m = (hi+lo)/2;
                        if (.1 + ds*m + out[i]*fw[m] < rhs) lo=m;
                        else hi=m;
                    }
                    double df = fw[hi]-fw[lo];
                    double a = (rhs-.1-ds*lo-out[i]*fw[lo])/(ds+out[i]*df);
                    double v = .1+ds*(lo+a);
                    err = std::max(err,std::abs(v-sw[i]));
                    sw[i] = v;
                    frac[i] = fw[lo]+a*df;
                }
                if (err < 1e-10) break;
                if (iter >= 39) return 1;
            }
        }
        double sum=0;
        for(int i=0;i<n;++i) sum+=sw[i]-.1;
        storage[month]=sum;
    }
    return 0;
}
