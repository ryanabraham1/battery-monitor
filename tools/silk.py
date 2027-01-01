"""Silkscreen: put every reference next to its part where it touches no pad, no mask opening, no other ink and no hole.

References that have no free spot within reach stay on the F.Fab assembly drawing only.
"""
import math
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
from gen_pcb import OX, OY, BW, BH, PL, pt
import design as D

GAP = 0.16


def bbox(item):
    bb = item.GetBoundingBox()
    return ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY


def hit(a, b, g=GAP):
    return a[0] - g < b[2] and b[0] - g < a[2] and a[1] - g < b[3] and b[1] - g < a[3]


def label_text():
    fuse = "40A" if D.BUILD == "120A" else "30A"
    return [  # text, x, y, size
        ("BATT-", 14, 6.2, 1.3), ("BATT+", 4, 40, 1.3), ("LOAD-", 33.6, 6.3, 1.3), ("LOAD+", 62.3, 5.4, 1.3),
        ("CHG+", 90.5, 7.2, 1.3), ("CHG-", 91, 40.2, 1.3),
        ("F2 %s MIDI FUSE" % fuse, 26, 39.6, 1.1), ("BOLTS J1 TO J14", 26, 41.3, 1.0),
        ("10A", 90, 22.6, 1.0), ("FRC BATTERY IR NODE", 84, 69.5, 1.4), ("PCB rev %s" % D.PCB_REV, 84, 72, 1.2),
        ("%s A build: R1 = %s" % (D.BUILD[:-1], "0.5 mOhm" if D.BUILD == "120A" else "1 mOhm"), 84, 74.2, 1.0),
        ("CAN A", 38, 72, 1.1), ("CAN B", 69, 72, 1.1), ("TERM", 58.3, 62.8, 0.9), ("NFC", 96, 60, 1.0),
        ("THERMOSTAT", 32.7, 51.2, 0.9), ("RESET", 7.4, 82.3, 0.8), ("BOOT", 22.5, 45.9, 0.8), ("USB", 30.6, 84.5, 1.0),
        ("TX", 10, 45.9, 0.8), ("RX", 12.54, 45.9, 0.8), ("GND", 15.3, 45.9, 0.8),
    ]


# names for the test points, which say more than "TP4"
TPNAME = {"TP1": "VBAT", "TP2": "IN+", "TP3": "IN-", "TP4": "GATE", "TP5": "3V3", "TP8": "GND", "TP9": "PULSE"}


def place(bd):
    b = bd.b
    from gen_pcb import CUTOUT
    solid = [CUTOUT]                                       # mask openings, holes and ink already on the board
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            solid.append(bbox(pd))
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS:
                x = bbox(g)
                if isinstance(g, pcbnew.PCB_SHAPE) and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:     # diagonals: sample them
                    a, c = g.GetStart(), g.GetEnd()
                    n = max(1, int(math.hypot(a.x - c.x, a.y - c.y) / 3e5))
                    for i in range(n + 1):
                        px, py = ToMM(a.x + (c.x - a.x) * i / n) - OX, ToMM(a.y + (c.y - a.y) * i / n) - OY
                        solid.append((px - 0.07, py - 0.07, px + 0.07, py + 0.07))
                else:
                    solid.append(x)
    # bodies: nothing printed under a part can be read
    bodies = {}
    for fp in b.GetFootprints():
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        if cy.OutlineCount():
            bb = cy.BBox()
            bodies[fp.GetReference()] = (ToMM(bb.GetLeft()) - OX + 0.2, ToMM(bb.GetTop()) - OY + 0.2, ToMM(bb.GetRight()) - OX - 0.2, ToMM(bb.GetBottom()) - OY - 0.2)

    def clear(box, own=None):
        if box[0] < 0.5 or box[1] < 0.5 or box[2] > BW - 0.5 or box[3] > BH - 0.5:
            return False
        return not any(hit(box, o) for o in solid) and not any(hit(box, o, 0.0) for r, o in bodies.items())

    bad = []
    for s, x, y, size in label_text():
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(max(0.12, size * 0.14)))
        best = None
        for r in range(0, 30):
            for k in range(1 if r == 0 else 16):
                q = (x + 0.25 * r * math.cos(k * math.pi / 8), y + 0.25 * r * math.sin(k * math.pi / 8))
                t.SetPosition(pt(*q))
                if clear(bbox(t)):
                    best = q
                    break
            if best:
                break
        if best:
            b.Add(t); solid.append(bbox(t))
        else:
            bad.append(s)
    fab_only = []
    order = sorted(b.GetFootprints(), key=lambda f: (not f.GetReference()[0] in "JKUQFRLDS", len(f.GetReference())))
    for fp in order:
        ref, t = fp.GetReference(), fp.Reference()
        if ref in TPNAME:
            t2 = pcbnew.PCB_TEXT(b); t2.SetText(TPNAME[ref]); t2.SetLayer(pcbnew.F_SilkS); t.SetVisible(False)
            b.Add(t2); t = t2
        elif ref[0] == "H":
            t.SetVisible(False); continue
        t.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        x0, y0, x1, y1 = bodies.get(ref) or bbox(fp)
        x0, y0, x1, y1 = x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2
        cands = []
        for ang in (0, 90):
            if isinstance(t, pcbnew.PCB_FIELD):
                t.SetKeepUpright(False)
            t.SetTextAngleDegrees(ang)
            t.SetPosition(pt(50, 50)); bb = bbox(t)
            w, h = bb[2] - bb[0], bb[3] - bb[1]
            ox, oy = (bb[0] + bb[2]) / 2 - 50, (bb[1] + bb[3]) / 2 - 50
            for off in (0.05, 0.3, 0.6, 1.0, 1.5):
                for f in (0, -0.25, 0.25, -0.5, 0.5, -0.8, 0.8):
                    mx, my = (x0 + x1) / 2 + f * (x1 - x0), (y0 + y1) / 2 + f * (y1 - y0)
                    for cx, cy in ((mx, y0 - h / 2 - off), (mx, y1 + h / 2 + off), (x0 - w / 2 - off, my), (x1 + w / 2 + off, my)):
                        cands.append((off + abs(f) * 0.8 + (0.15 if ang else 0), ang, cx - ox, cy - oy))
        for _, ang, cx, cy in sorted(cands):
            t.SetTextAngleDegrees(ang); t.SetPosition(pt(cx, cy))
            if clear(bbox(t)):
                solid.append(bbox(t))
                break
        else:
            fab_only.append(ref)
            if ref in TPNAME:
                b.Remove(t)
            else:
                t.SetVisible(False)
    print("silkscreen labels without room:", bad or "none", "| references on the assembly drawing only:", fab_only or "none")
