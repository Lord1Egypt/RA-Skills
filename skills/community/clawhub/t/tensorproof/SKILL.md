---
name: tensorproof
description: Checking whether a spacetime obeys the classical energy conditions is easy to get subtly wrong — read the stress-energy tensor in a frame that is not truly orthonormal and the margins move. tensorproof is a Python library that measures NEC, WEC, SEC and DEC at arbitrary precision, makes the frame choice explicit (fully metric-orthonormal adapted frame, Hawking-Ellis Type-I classification with the D3 discriminant), and can certify a margin bound over a whole cell of a parameter grid instead of a single point. Given a metric as a Python callable, it computes the Einstein tensor and returns the energy-condition margins. Use when asked to check whether a metric or stress-energy tensor satisfies or violates the null, weak, strong or dominant energy conditions, to compute energy-condition margins or a Hawking-Ellis type for a given metric, or to audit a GR spacetime numerically at high precision. Not for symbolic tensor algebra from scratch (use sympy or SageManifolds), numerical evolution of spacetimes, or plotting.
license: MIT
compatibility: Requires Python 3.10+ with NumPy and mpmath. Installing needs network access to GitHub; the library itself runs fully offline.
---

# tensorproof

## What this tool does

tensorproof is a Python library of auditing instruments for energy
conditions in general-relativity spacetimes. You hand it a metric — as a
callable, or as a metric plus its derivative tensors — and it measures,
at arbitrary precision, whether the classical energy conditions (NEC,
WEC, SEC, DEC) hold at a point, and can bound that measurement over a
whole cell of a parameter grid.

It contains instruments only. It makes no claim about any spacetime.

## Install

```bash
pip install tensorproof
```

From source:

```bash
pip install git+https://github.com/RakTikoo/tensorproof
```

This provides the `tensorproof` Python package. There is no command-line
tool; everything is called from Python.

## Run

The easiest way in is the metric-callable front end,
`tensorproof.frontend.audit_metric`. Hand over a metric as a callable
`g(x)` plus a point, and get back the audit at that point:

```python
import math

from tensorproof import frontend

def g(x):  # Schwarzschild, M = 1, spherical coords
    t, r, th, ph = [float(v) for v in x]
    f = 1 - 2.0 / r
    return [[-f, 0, 0, 0], [0, 1 / f, 0, 0],
            [0, 0, r * r, 0],
            [0, 0, 0, r * r * math.sin(th) ** 2]]

res = frontend.audit_metric(g, [0.0, 5.0, 1.047, 1.0])
print(res['margins'])      # ~0: Schwarzschild is vacuum
print(res['diff_error'])   # the differencing estimate,
                           # reported with the result
```

Derivatives come two ways, and they are not equivalent:

- **Supplied (preferred).** Pass `dg` and `ddg` callables —
  `dg(x)[e][i][j] = ∂ₑ gᵢⱼ`, `ddg(x)[e][f][i][j] = ∂ₑ∂f gᵢⱼ` — and they
  are used exactly as given. Nothing is differenced anywhere on this
  path; the read is as exact as your formulas. Supply both or neither.
- **Differenced.** Pass only `g(x)` and the front end computes the
  derivatives by arbitrary-precision central differencing with
  Richardson extrapolation and step control. The result then carries a
  `diff_error` estimate for each derivative tensor, and if the estimate
  exceeds the tolerance (`diff_tol`, default 1e-12) the result says so
  in plain language (`diff_warning`, `within_tol = False`) — a
  differenced read is never presented as exact. A metric callable
  returning float64 values has a float64 noise floor and the estimate
  will show it: expect the flag, and either supply derivatives or set a
  tolerance you accept knowingly.

The optional `n` argument is the spatial direction (coordinate
components) for the adapted true frame; it need not be pre-normalised.

To bound a read over a whole cell instead of one point, use
`tensorproof.certificate.cell_certificate` with any point-read callable
returning `{'min_margin': ..., 'D3n': ...}` over (r, θ): the cell
certifies when sampled_min − B > 0 on both legs, where B is built from
Richardson-allowance stencil bounds and a secant floor with safety
factor 2.

## Reading the results

`audit_metric` returns a dict. The keys that carry the verdict:

- `margins` / `min_margin` — the NEC/WEC/SEC/DEC margins in the true
  frame and their minimum. Positive margins mean the conditions hold at
  that point; the minimum is the tightest one.
- `typeI` — whether the stress-energy tensor is Hawking–Ellis Type I.
  The margins are the Type-I read; if `typeI` is false, read the result
  as a classification, not as margins.
- `D3n` — the D3 read: the cubic discriminant of the characteristic
  polynomial of the (t, radial, in-plane) 3×3 block, normalised by s⁴ —
  a sharp Type-I/degeneracy diagnostic.
- `frame_error` — the exact orthonormality defect of the frame the read
  was taken in. Check it before trusting a read.
- `path` — `'supplied'` or `'differenced'`, which derivative path was
  used. On the differenced path, `diff_error`, `diff_warning` and
  `within_tol` report the differencing estimate and whether it stayed
  inside tolerance.
- `G`, `T`, `That` — the Einstein tensor, the stress-energy tensor and
  its framed form, for inspection.

## The modules

- **`tensorproof.frontend`** — the metric-callable front end described
  above. It orchestrates the instruments below and changes none of them.
- **`tensorproof.frames`** — adapted orthonormal frames for an ADM-form
  metric and a spatial direction, in float64 and in mpmath. Two mp
  frames are provided on purpose: the *metric frame* (tangential legs
  Euclidean-normalised) and the *true frame* (every leg normalised in g
  itself). They coincide iff the spatial metric's tangential eigenvalue
  is 1; on a conformally wrapped metric (Phi != 1) the metric frame is
  NOT orthonormal and misreads margins. `check_frame_mp` measures the
  defect exactly — run it before trusting a metric-frame read.
- **`tensorproof.spectrum`** — Hawking–Ellis reads from a framed stress
  tensor: Type-I classification and NEC/WEC/SEC/DEC margins, in mpmath
  (strict tolerance) and an independent float64 implementation, plus the
  D3 read.
- **`tensorproof.einstein`** — the Einstein tensor from a metric and
  its first/second derivative tensors (no finite differencing, no
  ansatz): a batched float64 core completed for all derivative
  directions e = 0..3 (time-dependent metrics included; the
  stationary-only specialisation is exact for stationary metrics and
  silently wrong otherwise), and an mpmath single-point twin.
- **`tensorproof.tcov`** — arbitrary-precision stress-energy for one
  radial-profile metric family (g_tt = −Phi·e^{2a(r)},
  g_tx = −Phi·β·S(r), g_ij = Phi·(δ_ij + ψ n_i n_j), Phi = e^{2σ(r)}),
  with the four profiles supplied as radial jets (value, 1st, 2nd
  derivative) evaluated in mpmath, and a combined point-read helper
  (true frame by default).
- **`tensorproof.certificate`** — the margin-variation cell
  certificate described above: from point reads to a bound over a whole
  cell of (r, θ) space.

## Limits

- Instruments only: a positive margin is a measurement at the stated
  precision, in the stated frame — not a claim that a spacetime is
  physical, buildable or traversable.
- Point reads are taken in one adapted frame along one spatial
  direction `n`. The frame subtlety is real: on a wrapped metric the
  metric frame misreads margins, which is why the true frame is the
  default and `check_frame_mp` exists.
- The differenced derivative path is an estimate with a reported error,
  never an exact read; a float64 metric callable raises its noise floor
  to float64 levels no matter what precision the differencing runs at.
- `tcov` covers one radial-profile metric family only. Other metrics go
  through the front end / Einstein core, not through `tcov`.
- The cell certificate bounds the variation of your point read over the
  cell under its stencil construction (Richardson allowance + secant
  floor, safety factor 2); it certifies the read, and inherits whatever
  the point read itself assumes.
- Margins are the Type-I read. For non-Type-I stress tensors the
  classification is reported and the margin read does not apply.
