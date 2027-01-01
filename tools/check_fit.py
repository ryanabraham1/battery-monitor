"""Do the lugs, bolts, fuse, plugs and wires fit, and how far is each live lug from copper on any other net?

    python tools/check_fit.py        (needs cadquery, "manifold3d<4", scipy, pillow)
"""
import math, sys
import numpy as np
from manifold3d import Manifold, Mesh
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
import boardfile as BF
import gen_models as GM

BW, BH, H = 100.0, 90.0, 0.1
SWING = 15          # degrees a ring terminal may turn while its nut is tightened


def solid(shape):
    v, t = shape.val().tessellate(0.05, 0.3)
    v = np.round(np.array([p.toTuple() for p in v]), 4)
    uniq, idx = np.unique(v, axis=0, return_inverse=True)          # weld the per-face meshes together
    t = idx.reshape(-1)[np.array(t)]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return Manifold(Mesh(vert_properties=uniq.astype(np.float32), tri_verts=t.astype(np.uint32)))


def assembly(pl):
    """ref -> list of solids in board coordinates (x right, y = -pcb y, z up from the board top)"""
    parts = {}
    for ref, fn in {"J8": GM.usb_c, "J9": GM.rj45, "J10": GM.rj45, "K1": GM.relay, "R1": GM.shunt, "F1": GM.fuse_2410, "SW1": GM.switch, "SW2": GM.switch, "FL1": GM.choke}.items():
        parts[ref] = [solid(s) for s, _ in GM.placed(ref, fn(), pl)]
    for ref, (_, fn) in GM.HARDWARE.items():
        parts[ref + " hardware"] = [solid(s) for s, _ in GM.placed(ref, fn(), pl)]
    # bodies whose models come with KiCad: (width, depth, z0, z1) before rotation
    for ref, (w, d, z0, z1, dx, dy) in {"Q1": (16.0, 10.4, 0, 4.8, -1.9, 0), "C18": (8.4, 6.8, 0, 7.9, 0, 0), "D2": (8.1, 6.2, 0, 2.6, 0, 0), "D3": (5.6, 3.9, 0, 2.5, 0, 0),
                                        "D4": (5.3, 2.8, 0, 2.3, 0, 0), "L1": (4.1, 4.1, 0, 2.1, 0, 0), "U1": (25.6, 18.1, 0, 3.2, 0, 0), "J11": (17.5, 5.8, 0, 7.0, -6.25, -.5),
                                        "J13": (7.5, 5.8, 0, 7.0, 1.25, .5), "J7": (2.6, 7.7, 0, 8.6, 2.54, 0), "JP1": (5.1, 5.1, 0, 8.6, 1.27, -1.27),
                                        "TH3": (1.7, .9, 0, .9, 0, 0), "R6": (.9, 1.7, 0, .6, 0, 0), "U2": (5, 3, 0, 1.1, 0, 0), "U3": (6, 5, 0, 1.8, 0, 0)}.items():
        x, y, r = pl[ref]
        if ref in ("J11",):
            b = Manifold.cube([5.8, 17.5, z1 - z0]).translate([x - 2.4 - .5, -y - 15.0, z0])
        elif ref in ("J7",):
            b = Manifold.cube([7.7, 2.6, z1]).translate([x - 1.3, -y - 1.3, 0])
        elif ref in ("U1", "U2", "TH3"):
            b = Manifold.cube([w, d, z1 - z0], True).translate([x, -y, (z0 + z1) / 2])
        elif ref in ("D4", "C18"):
            b = Manifold.cube([d, w, z1 - z0], True).translate([x, -y, (z0 + z1) / 2])
        else:
            b = Manifold.cube([w, d, z1 - z0], True).translate([x + dx, -y + dy, (z0 + z1) / 2])
        parts[ref] = [b]
    return parts


def collisions(parts):
    bad, names = [], list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a.split()[0] == b.split()[0]:
                continue                                  # a plug is meant to overlap its own socket
            v = sum((p ^ q).volume() for p in parts[a] for q in parts[b])
            if v > 0.05:
                bad.append((a, b, round(v, 2)))
    return bad


def lug_clearance(tree, pl):
    """J1 and J14 carry the fuse blades flat on their pads; the BATT+ lug lies on top of the blade at J1.

    Shortest distance from the metal of each ring terminal / washer to copper of any other net on the face it touches."""
    nets = {"J1": "/VBAT_RAW", "J2": "/GND", "J3": "/CHG_P", "J4": "/GND", "J5": "/VNODE", "J6": "/LOAD_N", "J14": "/VBAT_F"}
    kinds = {"J1": ("6AWG_M5", 180, 10), "J2": ("6AWG_M4", 180, 9), "J3": ("12AWG_M4", 0, 9), "J4": ("12AWG_M4", 0, 9), "J5": ("8AWG_M4", 90, 9), "J6": ("8AWG_M4", 90, 9), "J14": (None, 0, 10)}
    yy, xx = np.mgrid[0:int(BH / H), 0:int(BW / H)]
    xx, yy = (xx + .5) * H, (yy + .5) * H
    res = {}
    for ref, net in nets.items():
        x, y, _ = pl[ref]
        for layer in ("F.Cu", "B.Cu"):
            im = Image.new("1", (int(BW / H), int(BH / H))); dr = ImageDraw.Draw(im)
            for c in BF.copper(tree, layer, net):
                if c[0] == "poly":
                    dr.polygon([(p[0] / H, p[1] / H) for p in c[1]], fill=1)
                elif c[0] == "disc":
                    dr.ellipse([(c[1] - c[3]) / H, (c[2] - c[3]) / H, (c[1] + c[3]) / H, (c[2] + c[3]) / H], fill=1)
                elif c[0] == "line":
                    dr.line([c[1] / H, c[2] / H, c[3] / H, c[4] / H], fill=1, width=max(1, int(c[5] / H)))
                else:
                    dr.rectangle([c[1] / H, c[2] / H, c[3] / H, c[4] / H], fill=1)
            dist = distance_transform_edt(~np.array(im)) * H
            kind, ang, wd = kinds[ref]
            metal = np.hypot(xx - x, yy - y) <= wd / 2
            if layer == "F.Cu" and ref in ("J1", "J14"):                     # fuse blade, 5.5 mm past the stud and up to the fuse body
                d = 1 if ref == "J1" else -1
                metal |= ((xx - x) * d > -5.5) & ((xx - x) * d < GM.BODY[0]) & (abs(yy - y) < 5)
            if layer == "F.Cu" and kind:
                od, t, l, bd, bl, _ = GM.LUG[kind]
                for da in range(-SWING, SWING + 1, 5):
                    a = math.radians(ang + da)
                    u, v = (xx - x) * math.cos(a) - (yy - y) * math.sin(a), (xx - x) * math.sin(a) + (yy - y) * math.cos(a)
                    metal |= (np.hypot(xx - x, yy - y) <= od / 2) | ((u > 0) & (u < l + bl) & (abs(v) < bd / 2))
            res[ref, layer] = dist[metal].min()
    return res


def slot(tree, pl):
    """Smallest gap between the fuse body and the edge of the slot it hangs through."""
    for g in BF.find(tree, "gr_poly"):
        if str(BF.first(g, "layer")[1]) == "Edge.Cuts":
            pts = [(float(p[1]) - BF.OX, float(p[2]) - BF.OY) for p in BF.find(BF.first(g, "pts"), "xy")]
            x0, x1, y0, y1 = GM.BODY
            x, y = pl["J1"][:2]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            return min(x + x0 - min(xs), max(xs) - x - x1, y + y0 - min(ys), max(ys) - y - y1)
    return -1.0


def main():
    tree = BF.load(); pl = BF.placement(tree)
    bad = collisions(assembly(pl))
    print("parts / hardware touching each other:", bad or "none")
    ok = not bad
    gap, can = slot(tree, pl), math.dist(pl["J5"][:2], pl["C18"][:2]) - 3.15
    bare = GM.LUG["8AWG_M4"][2] + GM.LUG["8AWG_M4"][4] / 2
    print("fuse body to slot edge: %.1f mm | LOAD+ stud to the can of C18: %.1f mm (bare part of the lug reaches %.1f mm)" % (gap, can, bare))
    ok &= gap >= 0.4 and can > bare + 1
    print("bare metal of lug or washer to the nearest copper of another net (lug free to turn %d deg either way):" % SWING)
    res = lug_clearance(tree, pl)
    for ref in ("J1", "J14", "J2", "J3", "J4", "J5", "J6"):
        print("  %-4s top %.1f mm, bottom %.1f mm" % (ref, res[ref, "F.Cu"], res[ref, "B.Cu"]))
        ok &= min(res[ref, "F.Cu"], res[ref, "B.Cu"]) >= 1.0
    print("OK" if ok else "CHECK FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
