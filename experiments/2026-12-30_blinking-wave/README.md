# A blinking first-order CA that computes the wave equation (2026-12-30)

Question (user, vibe 000014 in graph_computation): a first-order cellular automaton (the state
at step k+1 depends only on step k) can blink. Watched at even steps only, it is an automaton
with a more complicated rule. Can such a case model the wave equation, as a second-order
automaton (the state at step k+1 depends on steps k and k−1) can?

The assessment in vibe 000014: not with one number per cell and the same linear rule
everywhere (one real Fourier multiplier per wave vector, where a wave needs two); possible
when a second number per point comes from the state, from a two-colour pattern in space,
or from a background the rule makes itself. This experiment checks the second way.

## The rule

A cell's state is a colour bit and a value:

- **F** ("fresh"): the value is u at the current step k;
- **O** ("old"): the value is u at step k − 1.

The initial state is a checkerboard of the two colours. Each step:

- an O cell becomes F with value ½ · S − (its own value), where S is the sum of its 4 side
  neighbours' values (on the checkerboard they are all F);
- an F cell becomes O and keeps its value.

Every cell flips its colour bit at every step: a blinking automaton. Watched every second
step, the colour pattern looks the same each time.

Why it is the wave equation: the leapfrog scheme u^{k+1} = 2u^k − u^{k−1} + c²Δu^k (Δ the
5-point discrete Laplacian, grid step and time step 1) at its stability limit c² = ½ loses
its centre term: u^{k+1}(x) = ½ · (sum of the 4 side neighbours of x at step k) − u^{k−1}(x).
On a checkerboard in space and time, a cell that updates needs its side neighbours at step k
(the other colour) and its own value at step k − 1, which it kept: exactly the rule above.
The automaton packs two time steps into one state: one colour holds u^k, the other u^{k−1}.

## Files

- `wave.py`: the rule (`ca_step`), the leapfrog scheme, and four checks: exact arithmetic
  against leapfrog, the wave speed, an integer version with 256 states, reversibility.
- `rounding.py`: the integer rule with S/2 rounded down or to the nearest even integer,
  without wrapping the values, to see the drift of the mean.
- `mass.py`: the integer rule with a small restoring term ("mass"), 128 values.
- `big.py`: the same with 128 and with 65 536 values, the error against exact arithmetic.
- `results.txt`: the output of the four scripts.

Run each with the graph_computation venv (NumPy only), from this directory:

```bash
../../../graph_computation/.venv/bin/python wave.py
```

(with the data repository next to the graph_computation checkout). Fields are 200 × 200
tori with a Gaussian bump (σ = 3 cells) at rest in the middle. The ring radius in the
outputs is meaningful only until the ring wraps around the torus, about step 140.

## Results

| check | result |
|---|---|
| Exact arithmetic against leapfrog | identical, cell for cell, after 60 steps (on F cells u^k, on O cells u^{k−1}) |
| Wave speed (radius of the peak of the radial profile, steps 20–120) | 0.70 cells/step; long-wave theory 1/√2 ≈ 0.707 |
| Integer rule, S/2 rounded down | breaks within about 50 steps: the mean of the field accelerates (−6 at step 50, −3000 at step 300) |
| Integer rule, any rounding that is a function of S | exactly reversible: 300 steps backwards (old = ½S − new) return the initial state |

**Why rounding breaks it.** A uniform field growing at a constant rate, u = a + bt, solves
the wave equation: nothing pulls the mean back. Rounding down adds a bias of about −¼ per
step to it, and the mean runs away quadratically. Rounding half to even only delays it
(mean −15 at step 300 with amplitude 40).

**Fix: a small mass.** new = 2b + round((S − 4b)(1 − ε)/2) − own, around a background value
b: the leapfrog scheme of the Klein–Gordon equation u_tt = c²Δu − m²u, m² ≈ 2ε. Still a
function of S and the own value, so still exactly reversible. With ε = 0.01 the mean stays
within ±0.3 over 400 steps.

**Precision against the number of states** (ε = 0.01; error: mean |integer − exact| over F
cells):

| values (states = 2 × values) | amplitude | signal at step 130 | error at step 130 |
|---|---|---|---|
| 128 (256 states) | 40 | 1.9 | 0.73 |
| 65 536 | 1 000 | 48 | 2.8 |
| 65 536 | 10 000 | 479 | 1.9 |

With 256 states the wave is visible but noisy, since the signal thins out as the ring spreads
in 2D; with 16-bit values it is clean. Ahead of the wave front the integer field stays
exactly at the background in every case.

**Limits.**

- The rule needs the sum of the 4 side neighbours apart from the diagonal ones, and the
  cell's own value. Nn / Ns rules see only the sum of the 8 neighbours (with the cell itself
  for Ns); on a checkerboard the diagonal neighbours have the cell's own colour, and no
  encoding of states separates the own value from the diagonal sum. So it is outside the
  rule families of `ca`.
- The checkerboard must be in the initial state; a defect in it breaks the scheme locally.

## Conclusion (user, 2026-12-30)

A smart way to package two time steps into one, but it needs an alternating checkerboard and
a special rule, and it adds nothing to what a second-order automaton does naturally. Not
pursued.
