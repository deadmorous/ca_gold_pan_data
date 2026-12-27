# SPDX-FileCopyrightText: 2026 Stepan Orlov
# SPDX-License-Identifier: GPL-3.0-or-later
"""Spatial features of a rule table (no simulation), for a uniform background state v:

- fixed: the uniform field v stays (f(B) is v or NoChange; B = 8v, or 9v with count_self).
- grow1: a single defect w on v gives birth: f at the sum of a background cell next to it
  (B + w - v) is neither v nor NoChange.
- xor: for some w, birth next to one defect but none next to two equal defects (mod-2 front).
- affine: for the defect state w that keeps it longest, the largest K such that the background
  cell's next state next to k = 0..K defects equals v + k*c mod N (NoChange read as v), c != 0.
- still: per state u, the share of a cell's reachable sums at which it stays (f is u or
  NoChange); mean over u. still_hi: the same over the upper half of the sums.
- nochange: the share of NoChange entries.
"""
import numpy as np

NC = -1


def parse(code: str):
    head, body = code.split(":", 1)
    n, self_ = int(head[:-1]), head[-1] == "s"
    entries = body.split(",") if n > 10 else list(body)
    return n, self_, [NC if e == "-" else int(e) for e in entries]


def features(code: str, v: int) -> dict:
    n, self_, f = parse(code)
    nb = 8 * (n - 1)                       # largest sum of the 8 neighbours
    total = lambda own, s8: s8 + own if self_ else s8
    nxt = lambda own, s8: own if f[total(own, s8)] == NC else f[total(own, s8)]
    B = 8 * v
    out = {"fixed": nxt(v, B) == v}
    grow1 = xor = False
    affine = 0
    for w in range(n):
        if w == v:
            continue
        d = w - v
        k_born = [nxt(v, B + k * d) != v if 0 <= B + k * d <= nb else None for k in (1, 2)]
        grow1 |= bool(k_born[0])
        xor |= bool(k_born[0]) and k_born[1] is False
        c = (nxt(v, B + d) - v) % n
        if c == 0:
            continue
        K = 0
        for k in range(1, 9):
            s = B + k * d
            if not 0 <= s <= nb or nxt(v, s) != (v + k * c) % n:
                break
            K = k
        affine = max(affine, K)
    still = [np.mean([nxt(u, s) == u for s in range(nb + 1)]) for u in range(n)]
    still_hi = [np.mean([nxt(u, s) == u for s in range(nb // 2, nb + 1)]) for u in range(n)]
    out.update(grow1=grow1, xor=xor, affine=affine, still=float(np.mean(still)),
               still_hi=float(np.mean(still_hi)), nochange=f.count(NC) / len(f))
    return out
