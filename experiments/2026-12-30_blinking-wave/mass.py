"""Integer rule with a small mass term, around a background b, in 128 values (256 states with
the phase bit): new = 2b + round_half_even((S - 4b) * (1 - eps) / 2) - own, mod 128, where
the rounding is a function of S alone (so the rule stays exactly reversible). The exact
(float) counterpart is the leapfrog scheme of u_tt = c^2 Lap u - m^2 u with m^2 ~ 2 eps."""
import numpy as np
from wave import side_sum, r2, x, y, bump, L

def rhe(v):                      # round half to even, elementwise
    return np.round(v).astype(np.int64)  # numpy rounds half to even

def run(eps, A, b=64, M=128, T=400, integer=True):
    phase = ((x + y) % 2 == 0).astype(int)
    val = (b + np.round(A * bump)).astype(np.int64) if integer else b + A * bump
    v0, p0 = val.copy(), phase.copy()
    out = []
    for k in range(1, T + 1):
        s = side_sum(np.where(phase == 1, val, 0)); o = phase == 0
        h = (s - 4 * b) * (1 - eps) / 2
        new = (2 * b + rhe(h) - val) % M if integer else 2 * b + h - val
        val = np.where(o, new, val); phase = 1 - phase
        if k in (25, 50, 100, 200, 400):
            f = phase == 1
            d = val[f] - b
            if integer: d = (d + M // 2) % M - M // 2
            # a ring (until it wraps around the torus, ~ step 140): peak of the radial profile
            rr = np.sqrt(r2)[f].round().astype(int)
            prof = np.bincount(rr, np.abs(d)) / np.maximum(np.bincount(rr), 1)
            out.append((k, round(float(d.mean()), 2), round(float(np.abs(d).max()), 1),
                        int(np.argmax(prof[5:])) + 5))
    back = None
    if integer:   # run backwards T steps
        for _ in range(T):
            s = side_sum(np.where(phase == 0, val, 0)); f = phase == 1
            old = (2 * b + rhe((s - 4 * b) * (1 - eps) / 2) - val) % M
            val = np.where(f, old, val); phase = 1 - phase
        back = bool((val == v0).all() and (phase == p0).all())
    return out, back

print("(step, mean of F cells - b, max |F - b|, ring radius)")
for eps in (0.0, 0.01, 0.03):
    print(f"eps={eps}: float  ", run(eps, 40, integer=False)[0])
    o, back = run(eps, 40)
    print(f"eps={eps}: integer", o, "reversible:", back)
