import numpy as np
from wave import side_sum, r2, x, y, bump
def run(eps, A, b, M, T=130):
    ph = ((x + y) % 2 == 0).astype(int); vi = (b + np.round(A * bump)).astype(np.int64)
    vf = b + A * bump; out = []
    for k in range(1, T + 1):
        o = ph == 0
        si = side_sum(np.where(ph == 1, vi, 0)); sf = side_sum(np.where(ph == 1, vf, 0))
        vi = np.where(o, (2*b + np.round((si - 4*b)*(1-eps)/2).astype(np.int64) - vi) % M, vi)
        vf = np.where(o, 2*b + (sf - 4*b)*(1-eps)/2 - vf, vf); ph = 1 - ph
        if k in (30, 60, 90, 130):
            f = ph == 1; di = ((vi[f] - b + M//2) % M) - M//2; df = vf[f] - b
            far = np.sqrt(r2)[f] > 0.7 * k + 15      # ahead of the wave front: should be 0
            out.append((k, round(float(np.abs(df).max()), 1),
                        round(float(np.abs(di - df).mean()), 2),
                        round(float(np.abs(di[far]).mean()), 2)))
    return out
print("(step, max|signal|, mean|int - float|, mean|int| ahead of the front)")
for A, b, M in ((40, 64, 128), (1000, 2**15, 2**16), (10000, 2**15, 2**16)):
    print(f"A={A}, {M} values, eps=0.01:", run(0.01, A, b, M))
