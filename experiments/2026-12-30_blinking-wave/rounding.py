"""The integer rule with different roundings of S/2, without the mod (to see the dynamics
apart from the state range): the mean of F cells (drift of the uniform mode) and the error
against the exact float run."""
import numpy as np
from wave import side_sum, ring_radius, r2, x, y, bump, L

def half(s, mode):
    if mode == "floor":
        return s // 2
    if mode == "half-even":      # S odd: round S/2 to the even neighbour; a function of S
        m = s // 2
        return np.where((s % 2 == 1) & (m % 2 == 1), m + 1, m)
    raise ValueError(mode)

def run(mode, A, T=300, mod=None):
    phase = ((x + y) % 2 == 0).astype(int)
    val = np.round(A * bump).astype(np.int64)
    fv, fp = A * bump, phase.copy()
    out = []
    for k in range(1, T + 1):
        s = side_sum(np.where(phase == 1, val, 0)); o = phase == 0
        new = half(s, mode) - val
        if mod: new = (new + mod // 2) % mod - mod // 2
        val = np.where(o, new, val); phase = 1 - phase
        fs = side_sum(np.where(fp == 1, fv, 0)); fo = fp == 0
        fv = np.where(fo, fs / 2 - fv, fv); fp = 1 - fp
        if k in (50, 100, 200, 300):
            f = phase == 1
            out.append((k, round(float(val[f].mean()), 2),
                        round(float(np.abs(val[f] - fv[f]).mean()), 2),
                        round(float(np.abs(fv[f]).max()), 1), ring_radius(val, f)))
    return out

for mode in ("floor", "half-even"):
    for A in (40, 1000):
        print(f"{mode:9} A={A:5}: (step, mean, mean|int-float|, max|float|, ring radius)",
              run(mode, A))
print("half-even A=40, values mod 128 (as 256 states):", run("half-even", 40, mod=128))
