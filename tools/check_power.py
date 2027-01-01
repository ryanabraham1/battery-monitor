"""Current flow in the finished high-current copper: resistance, loss, peak current density and heating.

    python tools/check_power.py [board.kicad_pcb]        (ordinary Python with numpy, scipy and pillow)

Reads the filled zones, pads and vias straight from the board file, turns every copper layer into a 0.2 mm resistor
mesh, joins the layers through the real via barrels and solves for the voltage at every point.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw
from sexp import parse, find, first
import design as D

BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "hw", "ir_node.kicad_pcb")
OX, OY, BW, BH, H = 100.0, 50.0, 100.0, 90.0, 0.2
LAYERS = {"F.Cu": 70e-6, "In1.Cu": 35e-6, "In2.Cu": 35e-6, "B.Cu": 70e-6}       # ordered: 2 oz outside, 1 oz inside
NAMES = list(LAYERS)
Z = dict(zip(NAMES, (0.0, 0.2e-3, 1.33e-3, 1.53e-3)))                            # depth of each layer
RHO = 1.72e-8 * 1.2          # copper at about 70 C
CV = 3.45e6                  # J/m3K
ALPHA = 1.1e-4               # m2/s, how fast heat spreads in copper
K_CU = 390.0
PLATING = 20e-6
PULSE_A, PULSE_S, GAP_S = (120.0, 0.1, 30) if D.BUILD == "120A" else (12.0, 0.1, 10)
CHARGE_A = 10.0

tree = parse(open(BOARD, encoding="utf8").read())
W, HH = int(BW / H), int(BH / H)
nm = {n[1]: str(n[2]) for n in find(tree, "net")}


def num(v):
    return float(v)


def raster(net):
    masks = {}
    for L in NAMES:
        im = Image.new("1", (W * 2, HH * 2)); dr = ImageDraw.Draw(im)
        for z in find(tree, "zone"):
            if str(first(z, "net_name")[1] if first(z, "net_name") else "") != net:
                continue
            for f in find(z, "filled_polygon"):
                if str(first(f, "layer")[1]) == L:
                    dr.polygon([((num(p[1]) - OX) / H * 2, (num(p[2]) - OY) / H * 2) for p in find(first(f, "pts"), "xy")], fill=1)
        masks[L] = np.array(im)[::2, ::2].copy()
    return masks


def pads(ref, nums):
    for fp in find(tree, "footprint"):
        if any(p[1] == "Reference" and p[2] == ref for p in find(fp, "property")):
            at = first(fp, "at"); a = math.radians(num(at[3]) if len(at) > 3 else 0)
            for p in find(fp, "pad"):
                if str(p[1]) in nums:
                    q = first(p, "at"); x, y = num(q[1]), num(q[2])
                    s = first(p, "size"); d = first(p, "drill")
                    yield (num(at[1]) - OX + x * math.cos(a) + y * math.sin(a), num(at[2]) - OY - x * math.sin(a) + y * math.cos(a),
                           num(s[1]), num(s[2]), num(q[3]) if len(q) > 3 else 0.0, str(p[2]), num(d[1]) if d and len(d) > 1 and not isinstance(d[1], list) and str(d[1]) != "oval" else 0.0, str(p[3]))


def region(ref, nums):
    """cells covered by the pads (largest pad only for a bolt lug), and the through holes that join layers there"""
    m, holes = np.zeros((HH, W), bool), []
    yy, xx = np.mgrid[0:HH, 0:W]; xx = (xx + .5) * H; yy = (yy + .5) * H
    for x, y, w, h, rot, kind, drill, shape in pads(ref, nums):
        if round(rot) % 180 == 90:
            w, h = h, w
        if kind == "thru_hole":
            holes.append((x, y, drill, w))
        r = np.hypot(xx - x, yy - y)
        m |= ((r <= w / 2) & (r >= drill / 2)) if shape == "circle" and drill else ((abs(xx - x) <= w / 2) & (abs(yy - y) <= h / 2))
    return m, holes


def solve(title, net, amps, src, dst):
    masks = raster("/" + net)
    sm, sh = region(*src); dm, dh = region(*dst)
    vias = [(num(first(v, "at")[1]) - OX, num(first(v, "at")[2]) - OY, num(first(v, "drill")[1]), 0) for v in find(tree, "via") if nm.get(first(v, "net")[1]) == "/" + net]
    for m, holes in ((sm, sh), (dm, dh)):
        masks["F.Cu"] |= m
        if holes:
            for L in NAMES[1:]:
                masks[L] |= m & (masks[L] | True) if L == "B.Cu" else masks[L]
    idx, n = {}, 0
    for L in NAMES:
        k = np.full((HH, W), -1); c = masks[L].sum(); k[masks[L]] = np.arange(n, n + c); idx[L] = k; n += c
    I, J, G = [], [], []
    for L in NAMES:
        g, k = LAYERS[L] / RHO, idx[L]
        for a, b in ((k[:, :-1], k[:, 1:]), (k[:-1], k[1:])):
            ok = (a >= 0) & (b >= 0); I.append(a[ok]); J.append(b[ok]); G.append(np.full(ok.sum(), g))
    links = []
    for x, y, d, _ in vias + sh + dh:
        last = None
        area = math.pi * d * 1e-3 * PLATING
        for L in NAMES:                                # ring of cells just outside the barrel, tied together
            steps = max(8, int(math.pi * d / H))
            ring = {(int((y + (d / 2 + H * .6) * math.sin(t)) / H), int((x + (d / 2 + H * .6) * math.cos(t)) / H)) for t in np.linspace(0, 2 * math.pi, steps, endpoint=False)}
            ring = [idx[L][r, c] for r, c in ring if 0 <= r < HH and 0 <= c < W and idx[L][r, c] >= 0]
            if not ring:
                continue
            if last:
                R = RHO * (Z[L] - last[1]) / area
                m = min(len(ring), len(last[0]))
                for a, b in zip(last[0][:m], ring[:m]):
                    I.append([a]); J.append([b]); G.append([1 / (R * m)])
                links.append((last[0][:m], ring[:m], R * m))
            last = (ring, Z[L])
    # the bolted terminal, pad solder or tab makes each contact one equipotential on the top side
    for cells, node in ((idx["F.Cu"][sm & masks["F.Cu"]], n), (idx["F.Cu"][dm & masks["F.Cu"]], n + 1)):
        I.append(cells); J.append(np.full(len(cells), node)); G.append(np.full(len(cells), 1e5))
    I, J, G = (np.concatenate([np.asarray(q) for q in v]) for v in (I, J, G))
    N = n + 2
    A = sp.coo_matrix((np.r_[-G, -G], (np.r_[I, J], np.r_[J, I])), (N, N)).tocsr()
    deg = -np.asarray(A.sum(1)).ravel()
    A = A + sp.diags(deg + 1e-9)
    rhs = np.zeros(N); rhs[n] = amps; rhs[n + 1] = -amps
    v = sla.spsolve(A.tocsc(), rhs)
    R = (v[n] - v[n + 1]) / amps
    # density per layer (A/mm2), ignoring the handful of hottest mesh corners
    peak, warm, vol = 0, 0, 0
    for L in NAMES:
        k = idx[L]; V = np.where(k >= 0, v[k], np.nan)
        gx = np.diff(V, axis=1)[:-1] / (H * 1e-3); gy = np.diff(V, axis=0)[:, :-1] / (H * 1e-3)
        j = np.hypot(np.nan_to_num(gx), np.nan_to_num(gy)) / RHO * 1e-6
        # pulse heating of this layer on its own: loss density averaged over the distance heat travels in the copper
        s = math.sqrt(2 * ALPHA * PULSE_S) / (H * 1e-3)
        body = gaussian_filter((k[:-1, :-1] >= 0).astype(float), s)
        rise = np.where(k[:-1, :-1] >= 0, gaussian_filter((j * 1e6) ** 2 * RHO, s) / np.maximum(body, 1e-3), 0) * PULSE_S / CV
        warm = max(warm, rise.max()); vol += (j > 0.05 * (j.max() or 1)).sum() * (H * 1e-3) ** 2 * LAYERS[L]
        hot = np.sort(j[j > 0])
        if len(hot):
            peak = max(peak, hot[-max(1, int(len(hot) * 0.001)) - 1])
    iv = max((abs(sum((v[a] - v[b]) / r for a, b in zip(*lk[:2]) for r in [lk[2]])) for lk in links), default=0)
    print("  %-34s %6.0f uohm %7.3f W  peak %5.0f A/mm2  busiest via/hole %4.1f A" % (title, R * 1e6, R * amps ** 2, peak, iv))
    jv = iv / (math.pi * 0.4e-3 * PLATING)
    return R, warm, jv ** 2 * RHO * 1.33e-3 ** 2 / (8 * K_CU), vol


def main():
    print("%s A pulse for %.0f ms:" % (int(PULSE_A), PULSE_S * 1e3))
    tot, worst, via, vol = 0, 0, 0, 0
    for a in (("fuse stud J14 -> shunt R1", "VBAT_F", PULSE_A, ("J14", ["1"]), ("R1", ["1"])), ("shunt R1 -> LOAD+ J5", "VNODE", PULSE_A, ("R1", ["2"]), ("J5", ["1"])),
              ("LOAD- J6 -> MOSFET drain", "LOAD_N", PULSE_A, ("J6", ["1"]), ("Q1", ["4"])), ("MOSFET source -> BATT- J2", "GND", PULSE_A, ("Q1", ["2", "3", "5", "6", "7"]), ("J2", ["1"]))):
        R, w, v, c = solve(*a); tot += R; worst = max(worst, w); via = max(via, v); vol += c
    print("  board copper in the loop %.0f uohm, %.1f W during the pulse, %.3f W averaged at one test per %d s" % (tot * 1e6, tot * PULSE_A ** 2, tot * PULSE_A ** 2 * PULSE_S / GAP_S, GAP_S))
    print("  hottest copper warms %.1f C per pulse, hottest via barrel %.1f C" % (worst, via))
    P = tot * PULSE_A ** 2
    print("  MOSFET stuck on: the current-carrying copper warms %.0f C in 5 s and %.0f C in 15 s with no help from the board or air" % (P * 5 / (vol * CV), P * 15 / (vol * CV)))
    print("%d A charge current, continuous:" % CHARGE_A)
    c = 0
    for a in (("CHG+ J3 -> fuse F1", "CHG_P", CHARGE_A, ("J3", ["1"]), ("F1", ["2"])), ("fuse F1 -> relay K1", "CHG_K", CHARGE_A, ("F1", ["1"]), ("K1", ["12"])),
              ("relay K1 -> shunt R1", "VNODE", CHARGE_A, ("K1", ["11"]), ("R1", ["2"])), ("shunt R1 -> fuse stud J14", "VBAT_F", CHARGE_A, ("R1", ["1"]), ("J14", ["1"])),
              ("CHG- J4 -> BATT- J2 (GND)", "GND", CHARGE_A, ("J4", ["1"]), ("J2", ["1"]))):
        R = solve(*a)[0]; c += R
    print("  total %.0f uohm, %.2f W" % (c * 1e6, c * CHARGE_A ** 2))


main()
