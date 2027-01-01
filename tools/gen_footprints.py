"""Write the project footprints in hw/IRNode.pretty that are not in KiCad's library, or that need a change.

    python tools/gen_footprints.py

R_Shunt_Bourns_CSS2H-3920      Bourns CSS2H-3920 land pattern (datasheet "Recommended Pad Layout")
TO-263-7_D2PAK-7               KiCad TO-263-7 without the centre lead pad: on the IRL40SC228 that lead is cut
                               short and is the drain, so a pad there would only cut the source copper in half
RJ45_Connfly_DS1128-09_Pad1.4mm  KiCad footprint with 1.4 mm signal pads, so CANL can leave between pins 1 and 3
ESP32-S3-WROOM-1_Edge          KiCad footprint without its 0.2 mm vias, antenna keep-out on every copper layer
                               sized for a module whose antenna sits on the board edge
Relay_SPDT_Omron_G2RL-1-E_NC14   KiCad footprint; the relay's unused NO contact has two pins, and numbering only one
                               of them stops KiCad from asking for a track between two unconnected pads
L_CommonModeChoke_TDK_ACT1210    TDK ACT1210 CAN choke, land pattern from the TDK datasheet (page 5)
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexp import FPDIR

OUT = os.path.join(os.path.dirname(__file__), "..", "hw", "IRNode.pretty")


def lib(path):
    return open(os.path.join(FPDIR, path), encoding="utf8").read()


def save(name, text):
    text = re.sub(r'\(footprint "[^"]+"', '(footprint "%s"' % name, text, count=1)
    with open(os.path.join(OUT, name + ".kicad_mod"), "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    print("wrote", name)


def blocks(text, kind):
    """yield (start, end) of every top-level (kind ...) block"""
    for m in re.finditer(r"^\t\(" + kind + r"\b", text, re.M):
        d, i, q = 0, m.start() + 1, False
        while True:
            c = text[i]
            if c == '"' and text[i - 1] != "\\":
                q = not q
            elif not q:
                d += (c == "(") - (c == ")")
                if d == 0:
                    break
            i += 1
        yield m.start(), i + 2


def drop(text, kind, test):
    for a, b in reversed(list(blocks(text, kind))):
        if test(text[a:b]):
            text = text[:a] + text[b:]
    return text


def line(x0, y0, x1, y1, layer, w):
    return '\t(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s"))\n' % (x0, y0, x1, y1, w, layer)


def rect(x0, y0, x1, y1, layer, w):
    return '\t(fp_rect (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (fill no) (layer "%s"))\n' % (x0, y0, x1, y1, w, layer)


def texts(y):
    return ('\t(property "Reference" "REF**" (at 0 %g 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(property "Value" "VAL**" (at 0 %g 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n' % (-y, y))


# ---------------------------------------------------------------- shunt
t = '(footprint "x"\n\t(version 20241229)\n\t(generator "gen_footprints.py")\n\t(layer "F.Cu")\n'
t += '\t(descr "Bourns CSS2H-3920 two-terminal shunt, 10.0 x 5.2 mm. Route the sense pair from the inner pad edges, under the part")\n'
t += '\t(attr smd)\n' + texts(4.3)
for n, x in (("1", -4.15), ("2", 4.15)):
    t += '\t(pad "%s" smd roundrect (at %g 0) (size 2.7 6.2) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.05))\n' % (n, x)
t += line(-2.4, -2.95, 2.4, -2.95, "F.SilkS", 0.12) + line(-2.4, 2.95, 2.4, 2.95, "F.SilkS", 0.12)
t += rect(-5, -2.6, 5, 2.6, "F.Fab", 0.1) + rect(-5.75, -3.35, 5.75, 3.35, "F.CrtYd", 0.05) + ")\n"
save("R_Shunt_Bourns_CSS2H-3920", t)

# ---------------------------------------------------------------- CAN common-mode choke
t = '(footprint "x"\n\t(version 20241229)\n\t(generator "gen_footprints.py")\n\t(layer "F.Cu")\n'
t += '\t(descr "TDK ACT1210 common-mode filter, 3.2 x 2.5 mm. Windings 1-4 and 2-3")\n\t(attr smd)\n' + texts(2.4)
for n, x, y in (("1", -1.525, -.5), ("2", -1.525, .5), ("3", 1.525, .5), ("4", 1.525, -.5)):
    t += '\t(pad "%s" smd rect (at %g %g) (size 1.05 0.6) (layers "F.Cu" "F.Mask" "F.Paste"))\n' % (n, x, y)
t += line(-1.6, -1.45, 1.6, -1.45, "F.SilkS", 0.12) + line(-1.6, 1.45, 1.6, 1.45, "F.SilkS", 0.12)
t += rect(-1.6, -1.25, 1.6, 1.25, "F.Fab", 0.1) + rect(-2.3, -1.6, 2.3, 1.6, "F.CrtYd", 0.05) + ")\n"
save("L_CommonModeChoke_TDK_ACT1210", t)

# ---------------------------------------------------------------- D2PAK-7
t = lib("Package_TO_SOT_SMD.pretty/TO-263-7_TabPin4.kicad_mod")
n0 = len(list(blocks(t, "pad")))
t = drop(t, "pad", lambda b: b.lstrip().startswith('(pad "4"') and "(at -7.65 0)" in b)
assert len(list(blocks(t, "pad"))) == n0 - 1
save("TO-263-7_D2PAK-7", t)

# ---------------------------------------------------------------- RJ45
t = lib("Connector_RJ.pretty/RJ45_Connfly_DS1128-09-S8xx-S_Horizontal.kicad_mod")
for a, b in reversed(list(blocks(t, "pad"))):
    blk = t[a:b]
    if re.match(r'\s*\(pad "[1-8]"', blk):
        assert "(size 1.5 1.5)" in blk
        t = t[:a] + blk.replace("(size 1.5 1.5)", "(size 1.4 1.4)") + t[b:]
save("RJ45_Connfly_DS1128-09_Pad1.4mm", t)

# ---------------------------------------------------------------- ESP32-S3-WROOM-1 at the board edge
t = lib("RF_Module.pretty/ESP32-S3-WROOM-1.kicad_mod")
t = drop(t, "pad", lambda b: '(pad "41" thru_hole' in b)
t = drop(t, "zone", lambda b: True)
for k in ("fp_line", "fp_text"):
    t = drop(t, k, lambda b: '"F.CrtYd"' in b or "Cmts.User" in b or "KEEP" in b.upper())
pts = " ".join("(xy %g %g)" % p for p in ((-12, -13.5), (12, -13.5), (12, -6.45), (-12, -6.45)))
t = t.rstrip()[:-1] + rect(-9.75, -13, 9.75, 13.5, "F.CrtYd", 0.05)
t += ('\t(zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (name "ANTENNA_KEEPOUT") (hatch full 0.5)\n'
      '\t\t(connect_pads (clearance 0)) (min_thickness 0.25)\n'
      '\t\t(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))\n'
      '\t\t(fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts %s)))\n)\n' % pts)
save("ESP32-S3-WROOM-1_Edge", t)

# ---------------------------------------------------------------- relay
t = lib("Relay_THT.pretty/Relay_SPDT_Omron_G2RL-1-E.kicad_mod")
hits = [(a, b) for a, b in blocks(t, "pad") if '(pad "14"' in t[a:b] and "(at 7.5 25" in t[a:b]]
assert len(hits) == 1
a, b = hits[0]
t = t[:a] + t[a:b].replace('(pad "14"', '(pad ""') + t[b:]
save("Relay_SPDT_Omron_G2RL-1-E_NC14", t)
