"""Option 2: a first-order CA, the same rule everywhere, whose state holds a phase bit and a
value. Phase F (fresh): the value is u at step k. Phase O (old): the value is u at step k-1.
Step: an O cell becomes F with value  floor(S/2) - own  (S: sum of its 4 side neighbours'
values, all F on a checkerboard); an F cell becomes O, keeping its value. Compared with the
leapfrog scheme u^{k+1} = 2u^k - u^{k-1} + c^2 Lap u^k at c^2 = 1/2."""
import numpy as np

def side_sum(a):
    return np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)

def ca_step(phase, val, mod=None, exact=False):
    """phase: 1 = F, 0 = O. The rule reads only the cell's own state and its 4 side
    neighbours' states (it checks they are F)."""
    s = side_sum(np.where(phase == 1, val, 0))
    nf = side_sum(phase)
    o = phase == 0
    assert (nf[o] == 4).all()          # every O cell sees 4 F side neighbours
    new = (s / 2 - val) if exact else (s // 2 - val)
    if mod:
        new = new % mod
    val = np.where(o, new, val)
    return 1 - phase, val

def leapfrog(u, uold, steps):
    for _ in range(steps):
        u, uold = side_sum(u) / 2 - uold, u
    return u, uold

L = 200
y, x = np.mgrid[0:L, 0:L]
r2 = (x - L / 2) ** 2 + (y - L / 2) ** 2
bump = np.exp(-r2 / (2 * 3.0 ** 2))


def ring_radius(field, mask):
    """The radius (cells) of the peak of the radial profile of |field| over `mask`, beyond 5."""
    r = np.sqrt(r2)[mask].round().astype(int)
    prof = np.bincount(r, np.abs(field[mask])) / np.maximum(np.bincount(r), 1)
    return int(np.argmax(prof[5:])) + 5


def main():
    # 1) float: the CA equals leapfrog on the F sublattice
    phase = ((x + y) % 2 == 0).astype(int)   # step 0: F where x+y even
    val = bump.copy()                          # a bump at rest: u^-1 = u^0
    u, uold = bump.copy(), bump.copy()
    T = 60
    for k in range(T):
        phase, val = ca_step(phase, val, exact=True)
    u, uold = leapfrog(u, uold, T)
    f = phase == 1
    print("1) float CA vs leapfrog after", T, "steps: max |diff| on F cells =",
          float(np.abs(val[f] - u[f]).max()), "; on O cells vs u^{k-1}:",
          float(np.abs(val[~f] - uold[~f]).max()))

    # 2) wave speed: radius of the peak of |u| (radial profile) against steps
    phase = ((x + y) % 2 == 0).astype(int); val = bump.copy()
    radii = []
    for k in range(1, 121):
        phase, val = ca_step(phase, val, exact=True)
        if k % 20 == 0:
            radii.append((k, ring_radius(val, phase == 1)))
    print("2) ring radius by step:", radii)
    ks, rs = np.array(radii).T
    print("   speed (cells/step) from a linear fit:", round(np.polyfit(ks, rs, 1)[0], 3),
          "; theory for long waves 1/sqrt(2) =", round(1 / np.sqrt(2), 3))

    # 3) integer CA with 256 states: phase bit + 7-bit value (mod 128), around 64
    A, M = 40, 128
    phase = ((x + y) % 2 == 0).astype(int)
    val0 = (64 + np.round(A * bump)).astype(np.int64)
    val = val0.copy(); ph0 = phase.copy()
    fl_phase, fl_val = phase.copy(), (64 + A * bump)
    hist = []
    for k in range(1, 301):
        phase, val = ca_step(phase, val, mod=M)
        fl_phase, fl_val = ca_step(fl_phase, fl_val, exact=True)
        if k in (50, 100, 200, 300):
            f = phase == 1
            hist.append((k, ring_radius(val - 64.0, f),
                         round(float(np.abs(val[f] - fl_val[f]).mean()), 2),
                         round(float(np.abs(fl_val[f] - 64).max()), 1)))
    print("3) integer CA (states 0..255 = phase*128 + value): step, ring radius,",
          "mean |int - float| on F cells, max |float - 64|:", hist)

    # 4) exact reversibility of the integer rule: old = floor(S/2) - new (mod 128)
    def ca_back(phase, val, mod):
        # the cells that just became F were O: recover their old value; F -> O cells keep it
        s = side_sum(np.where(phase == 0, val, 0))   # their side neighbours are now O and hold u^k
        f = phase == 1
        old = (s // 2 - val) % mod
        return 1 - phase, np.where(f, old, val)
    for k in range(300):
        phase, val = ca_back(phase, val, M)
    print("4) 300 steps back: equals the initial state:",
          bool((val == val0).all() and (phase == ph0).all()))


if __name__ == "__main__":
    main()
