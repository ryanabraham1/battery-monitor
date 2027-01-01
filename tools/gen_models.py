"""3D models KiCad does not ship, plus everything that gets bolted or plugged on: written to hw/3d/*.step.

    pip install cadquery numpy
    python tools/gen_models.py

Connector and relay bodies follow the outline in the footprint and the height in the datasheet; they are for clearance
checks, not cosmetics. Lugs, bolts and wires use ordinary catalogue sizes (see LUG below) - measure yours.
Model frame: x right, y up (KiCad footprint y is down), z = 0 on the top of the board.
"""
import os, sys
import cadquery as cq

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hw", "3d"))
PCB_T = 1.6
STEEL, TIN, COPPER, BLACK, GREY, BRASS = (.62, .63, .66), (.80, .81, .83), (.78, .46, .26), (.12, .12, .13), (.35, .36, .38), (.80, .66, .30)
RED, WHITE, CREAM, BLUE = (.75, .10, .10), (.93, .93, .90), (.90, .87, .76), (.15, .25, .60)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(d, z0, z1, x=0, y=0):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def rod(d, a, b):
    v = cq.Vector(*b) - cq.Vector(*a)
    return cq.Workplane(cq.Plane(origin=a, normal=v.toTuple())).circle(d / 2).extrude(v.Length)


def hexa(af, z0, z1, hole=0):
    w = cq.Workplane("XY").polygon(6, af / 0.8660254).extrude(z1 - z0)
    return (w.cut(cyl(hole, 0, z1 - z0)) if hole else w).translate((0, 0, z0))


# ---- board parts
def usb_c():
    shell = box(-4.47, 4.47, -3.65, 3.65, 0, 3.26).edges("|Y").fillet(1.2)
    hollow = box(-4.17, 4.17, -4, 2.6, .3, 2.96).edges("|Y").fillet(1.0)
    return [(shell.cut(hollow), TIN), (box(-3.35, 3.35, -2.9, 2.7, 1.28, 1.98), BLACK), (box(-3.5, 3.5, 2.6, 4.2, .1, .5), TIN)]


def rj45():
    b = box(-6.63 + 2.2, 13.77 - 2.2, -7.81, 7.94, 0, 13.3)           # 16 mm wide body, opening toward the board edge
    b = b.cut(box(-2.3, 9.45, -7.9, 4.5, 2.6, 10.4)).cut(box(.55, 6.6, -7.9, 4.5, 10.3, 12.4))
    leds = [(box(x, x + 2.6, -7.95, -7.3, .9, 2.3), c) for x, c in ((-4.0, (.2, .7, .3)), (8.5, (.9, .7, .2)))]
    return [(b, GREY)] + leds + [(rod(.5, (x, y, 2), (x, y, -3)), TIN) for x, y in ((0, 0), (2.04, 0), (4.08, 0), (6.12, 0), (1.02, -1.78), (3.06, -1.78), (5.1, -1.78), (7.14, -1.78))]


def relay():
    pins = [(0, 0), (7.5, 0), (0, -15), (7.5, -15), (0, -20), (7.5, -20), (0, -25), (7.5, -25)]
    return [(box(-2.6, 10.1, -26.5, 2.5, .3, 15.7).edges("|Z").fillet(.5), BLUE)] + [(rod(1.0, (x, y, 1), (x, y, -3.3)), TIN) for x, y in pins]


def shunt():
    return [(box(-2.9, 2.9, -2.6, 2.6, .35, 1.0), BLACK), (box(-5, -2.9, -2.6, 2.6, 0, 1.0), TIN), (box(2.9, 5, -2.6, 2.6, 0, 1.0), TIN)]


def fuse_2410():
    return [(box(-1.95, 1.95, -1.25, 1.25, .1, 2.6), WHITE), (box(-3.05, -1.95, -1.35, 1.35, 0, 2.7), TIN), (box(1.95, 3.05, -1.35, 1.35, 0, 2.7), TIN)]


def switch():
    return [(box(-2.55, 2.55, -2.55, 2.55, 0, 1.0), BLACK), (box(-2.3, 2.3, -2.3, 2.3, 1.0, 1.25), TIN), (cyl(2.0, 1.25, 1.5), BLACK),
            (box(-3.3, -2.3, 1.5, 2.2, 0, .2), TIN), (box(2.3, 3.3, 1.5, 2.2, 0, .2), TIN), (box(-3.3, -2.3, -2.2, -1.5, 0, .2), TIN), (box(2.3, 3.3, -2.2, -1.5, 0, .2), TIN)]


def choke():
    return [(box(-1.6, 1.6, -1.25, 1.25, .3, 2.5), BLACK)] + [(box(x - .35, x + .35, y - .25, y + .25, 0, .35), TIN) for x in (-1.6, 1.6) for y in (-.5, .5)]


# ---- bolted hardware. wire: (ring dia, tongue thickness, hole centre to barrel, barrel dia, barrel length, insulation dia)
LUG = {"6AWG_M5": (11.5, 1.3, 8.0, 7.2, 9.0, 8.6), "6AWG_M4": (10.5, 1.3, 7.5, 7.2, 9.0, 8.6), "8AWG_M4": (9.5, 1.2, 7.0, 6.0, 8.0, 6.8), "12AWG_M4": (8.5, .9, 6.0, 4.0, 6.5, 4.6)}


def lug(kind, z, ang, colour, reach):
    """Ring terminal with heat-shrink over the barrel, pointing along +x and then turned by ang; reach = wire end from the hole."""
    od, t, l, bd, bl, wd = LUG[kind]
    hole = 5.3 if kind.endswith("M5") else 4.3
    tongue = cyl(od, 0, t).union(box(0, l + .5, -bd / 2, bd / 2, 0, t)).cut(cyl(hole, -1, t + 1))
    zc = bd / 2
    parts = [(tongue, TIN), (rod(bd + .8, (l, 0, zc + .4), (l + bl, 0, zc + .4)), BLACK), (rod(wd, (l + bl, 0, max(zc, wd / 2)), (reach, 0, max(zc, wd / 2))), colour)]
    return [(s.rotate((0, 0, 0), (0, 0, 1), ang).translate((0, 0, z)), c) for s, c in parts]


def bolt(m, length, head_af, head_h, washer_od, washer_t):
    """Hex bolt pushed up from below with a washer under its head; returns parts and the height its end reaches."""
    top = length - PCB_T - washer_t
    return [(cyl(washer_od, -PCB_T - washer_t, -PCB_T).cut(cyl(m + .3, -5, 0)), STEEL),
            (hexa(head_af, -PCB_T - washer_t - head_h, -PCB_T - washer_t), STEEL), (cyl(m, -PCB_T - washer_t, top), STEEL)], top


def m4_lug(kind, ang, colour, reach):
    b, _ = bolt(4, 16, 7, 2.8, 9, .8)
    t = LUG[kind][1]
    return b + lug(kind, 0, ang, colour, reach) + [(cyl(9, t, t + .8).cut(cyl(4.3, 0, 9)), STEEL), (hexa(7, t + .8, t + 5.8, 4), STEEL)]


BODY = (7, 23, -6, 6)        # fuse body seen from stud J1 (Littelfuse 498: 16 x 12 x 8 mm); it hangs through the slot in the board


def midi_fuse():
    z = .2
    body = box(7, 23, -6, 6, z - 2, z + 2).union(box(9.5, 20.5, -6, 6, z - 4, z + 4).edges("|Y").chamfer(1.5))
    blade = box(-5.5, 35.5, -5, 5, z - .2, z + .2).cut(cyl(5.5, 0, 20)).cut(cyl(5.5, 0, 20, 30))
    return [(body, BLACK), (blade, COPPER)]


def hw_J1():
    b, _ = bolt(5, 16, 8, 3.5, 10, 1)
    z = .4
    t = LUG["6AWG_M5"][1]
    return b + midi_fuse() + lug("6AWG_M5", z, 180, RED, 30) + \
        [(cyl(10, z + t, z + t + 1).cut(cyl(5.3, 0, 30)), STEEL), (hexa(8, z + t + 1, z + t + 6, 5), STEEL)]


def hw_J14():
    b, _ = bolt(5, 16, 8, 3.5, 10, 1)
    z = .4
    return b + [(cyl(10, z, z + 1).cut(cyl(5.3, 0, 30)), STEEL), (hexa(8, z + 1, z + 6, 5), STEEL)]


# ---- what plugs in
def mate_usb():
    return [(box(-4.1, 4.1, -3.9, 2.4, .45, 2.85).edges("|Y").fillet(1.0).cut(box(-3.45, 3.45, -3, 2.5, 1.2, 2.06)), TIN),
            (box(-6.2, 6.2, -24, -3.95, -1.6, 4.9).edges("|Y").fillet(2.0), BLACK), (rod(4, (0, -24, 1.65), (0, -40, 1.65)), BLACK)]


def mate_rj45():
    x = 3.57
    return [(box(x - 5.84, x + 5.84, -17.5, 4.2, 2.7, 10.3), (.85, .88, .92)), (rod(5.6, (x, -17, 6.4), (x, -40, 6.4)), BLUE)]


def mate_xh(n, direction, reach):
    """JST XHP-n housing with its wires, bent over toward direction (dx, dy)."""
    dx, dy = direction
    out = [(box(-2.45, 2.5 * (n - 1) + 2.45, -2.3, 3.4, 3.0, 9.8), CREAM)]
    for i in range(n):
        x = 2.5 * i
        # fan the wires so that they leave side by side
        out.append((rod(1.5, (x, 0, 9.5), (x, 0, 11.2)), (RED, BLACK, WHITE, BLUE, BRASS, GREY)[i % 6]))
        out.append((rod(1.5, (x, 0, 11.0), (x + dx * reach, dy * reach, 11.0)), (RED, BLACK, WHITE, BLUE, BRASS, GREY)[i % 6]))
    return out


BOARD_MODELS = {"usb_c_hro_type-c-31-m-12": usb_c, "rj45_connfly_ds1128": rj45, "relay_g2rl-1-e": relay, "shunt_css2h-3920": shunt,
                "fuse_2410": fuse_2410, "switch_ts-1187a": switch, "choke_act1210": choke}
# ref -> model of what is bolted or plugged onto it. Wire ends are measured from the hole.
HARDWARE = {"J1": ("hw_J1", hw_J1), "J14": ("hw_J14", hw_J14), "J2": ("hw_J2", lambda: m4_lug("6AWG_M4", 180, BLACK, 30)),
            "J6": ("hw_J6", lambda: m4_lug("8AWG_M4", 90, BLACK, 32)), "J5": ("hw_J5", lambda: m4_lug("8AWG_M4", 90, RED, 32)),
            "J3": ("hw_J3", lambda: m4_lug("12AWG_M4", 0, RED, 28)), "J4": ("hw_J4", lambda: m4_lug("12AWG_M4", 0, BLACK, 28)),
            "J8": ("mate_usb", mate_usb), "J9": ("mate_rj45", mate_rj45), "J10": ("mate_rj45", mate_rj45),
            "J11": ("mate_nfc", lambda: mate_xh(6, (0, 1), 26)), "J13": ("mate_tsw", lambda: mate_xh(2, (-1, 0), 40))}


def placed(ref, shape_list, gen_pcb_pl):
    """Move a footprint-frame model to board coordinates (x right, y = -pcb y)."""
    p = gen_pcb_pl[ref]
    r = p[2] if len(p) > 2 else 0
    return [(s.rotate((0, 0, 0), (0, 0, 1), r).translate((p[0], -p[1], 0)), c) for s, c in shape_list]


def save(name, parts):
    a = cq.Assembly(name=name)
    for i, (s, c) in enumerate(parts):
        a.add(s, name="%s_%d" % (name, i), color=cq.Color(*c))
    a.export(os.path.join(OUT, name + ".step"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in BOARD_MODELS.items():
        save(name, fn())
    for name, fn in dict(HARDWARE.values()).items():
        save(name, fn())
    print("wrote", len(os.listdir(OUT)), "models to", OUT)
