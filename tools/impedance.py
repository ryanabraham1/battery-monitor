"""Differential impedance of an edge-coupled outer-layer pair over the In1 ground plane (2-D field solver).

    python tools/impedance.py            needs: pip install numpy scipy

Finite-difference solution of Laplace's equation in the board cross-section, once with the real
dielectrics and once in air; Zdiff = 1 / (c * sqrt(Cd * Cd_air)). Good to a few percent, which is
tighter than an uncontrolled stack-up. The widths printed here are the ones used in gen_pcb.py.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

# 4-layer 1.6 mm stack-up, 2 oz outer copper, 7628 prepreg (see docs/requirements.md)
H, ER, T = 0.20, 4.4, 0.070          # prepreg height, its permittivity, finished outer copper (mm)
MASK, ER_MASK = 0.025, 3.5
C0 = 299792458.0
EPS0 = 8.854e-12


def zdiff(w, s, h=H, er=ER, t=T, d=0.01):
    """w = track width, s = edge-to-edge gap (mm). Odd mode, half the cross-section, x = 0 is the symmetry wall at 0 V."""
    W, Y = s / 2 + w + 8 * h, h + t + 8 * h
    nx, ny = int(round(W / d)) + 1, int(round(Y / d)) + 1
    x, y = np.arange(nx) * d, np.arange(ny) * d
    X, Yy = np.meshgrid(x, y, indexing="ij")
    tol = d / 4
    cond = (X >= s / 2 - tol) & (X <= s / 2 + w + tol) & (Yy >= h - tol) & (Yy <= h + t + tol)
    near = (X >= s / 2 - MASK) & (X <= s / 2 + w + MASK) & (Yy >= h) & (Yy <= h + t + MASK)
    eps = np.where(Yy < h - tol, er, np.where((Yy < h + MASK) | near, ER_MASK, 1.0))

    def cap(e):
        fixed = cond | (X < tol) | (Yy < tol) | (X > W - d - tol) | (Yy > Y - d - tol)
        v = cond.astype(float)
        idx = np.arange(nx * ny).reshape(nx, ny)
        rows, cols, vals = [], [], []
        diag = np.zeros(nx * ny)
        for a, b in (((slice(0, -1), slice(None)), (slice(1, None), slice(None))),
                     ((slice(None), slice(0, -1)), (slice(None), slice(1, None)))):
            g = (2 * e[a] * e[b] / (e[a] + e[b])).ravel()
            ia, ib = idx[a].ravel(), idx[b].ravel()
            rows += [ia, ib]; cols += [ib, ia]; vals += [-g, -g]
            np.add.at(diag, ia, g); np.add.at(diag, ib, g)
        rows.append(np.arange(nx * ny)); cols.append(np.arange(nx * ny)); vals.append(diag)
        A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols)))).tocsr()
        f = fixed.ravel()
        u = v.ravel().copy()
        free = ~f
        u[free] = spsolve(A[free][:, free], -A[free][:, f] @ u[f])
        return float(u @ (A @ u)) * EPS0      # energy -> capacitance of one line to the odd-mode reference (F/m)

    c, c_air = cap(eps), cap(np.ones_like(eps))
    return 2.0 / (C0 * np.sqrt(c * c_air))


if __name__ == "__main__":
    for name, w, s, target in [("USB, coupled", 0.25, 0.20, 90), ("USB through the ESD part (lines 1.5 mm apart)", 0.38, 1.50, 90),
                               ("CAN", 0.20, 0.50, 120), ("CAN", 0.20, 1.50, 120)]:
        z = zdiff(w, s)
        print("%-46s w %.2f  gap %.2f  ->  %5.1f ohm  (target %d, %+.0f %%)" % (name, w, s, z, target, 100 * (z / target - 1)))
