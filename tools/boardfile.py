"""Read positions, pads, tracks and filled copper straight from the .kicad_pcb (no KiCad needed)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, first

PATH = os.path.join(os.path.dirname(__file__), "..", "hw", "ir_node.kicad_pcb")
OX, OY = 100.0, 50.0


def load(path=PATH):
    return parse(open(path, encoding="utf8").read())


def placement(tree):
    """ref -> (x, y, rotation) in board millimetres, y down"""
    out = {}
    for fp in find(tree, "footprint"):
        at = [float(v) for v in first(fp, "at")[1:]]
        ref = [p[2] for p in find(fp, "property") if p[1] == "Reference"][0]
        out[str(ref)] = (at[0] - OX, at[1] - OY, at[2] if len(at) > 2 else 0.0)
    return out


def copper(tree, layer, skip_net):
    """Everything on a layer that is not on skip_net: ("poly", pts) | ("disc", x, y, r) | ("line", x1, y1, x2, y2, w) | ("rect", x0, y0, x1, y1)"""
    names = {str(n[1]): str(n[2]) for n in find(tree, "net")}
    for z in find(tree, "zone"):
        if first(z, "net_name") and str(first(z, "net_name")[1]) not in ("", skip_net):
            for f in find(z, "filled_polygon"):
                if str(first(f, "layer")[1]) == layer:
                    yield ("poly", [(float(p[1]) - OX, float(p[2]) - OY) for p in find(first(f, "pts"), "xy")])
    for v in find(tree, "via"):
        if names[str(first(v, "net")[1])] != skip_net:
            yield ("disc", float(first(v, "at")[1]) - OX, float(first(v, "at")[2]) - OY, float(first(v, "size")[1]) / 2)
    for t in find(tree, "segment"):
        if str(first(t, "layer")[1]) == layer and names[str(first(t, "net")[1])] != skip_net:
            a, b = first(t, "start"), first(t, "end")
            yield ("line", float(a[1]) - OX, float(a[2]) - OY, float(b[1]) - OX, float(b[2]) - OY, float(first(t, "width")[1]))
    for fp in find(tree, "footprint"):
        at = [float(v) for v in first(fp, "at")[1:]]
        a = math.radians(at[2] if len(at) > 2 else 0)
        for p in find(fp, "pad"):
            net = str(first(p, "net")[2]) if first(p, "net") else "none"
            ls = [str(q) for q in first(p, "layers")[1:]]
            if net == skip_net or str(p[2]) == "np_thru_hole" or not (layer in ls or "*.Cu" in ls):
                continue
            q = [float(v) for v in first(p, "at")[1:]]
            w, h = (float(v) for v in first(p, "size")[1:3])
            if round(q[2] if len(q) > 2 else 0) % 180 == 90:
                w, h = h, w
            x, y = at[0] - OX + q[0] * math.cos(a) + q[1] * math.sin(a), at[1] - OY - q[0] * math.sin(a) + q[1] * math.cos(a)
            yield ("rect", x - w / 2, y - h / 2, x + w / 2, y + h / 2)
