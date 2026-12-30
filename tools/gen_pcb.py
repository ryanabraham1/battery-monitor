"""Build hw/ir_node.kicad_pcb from design.py: outline, placement, nets, pours, Kelvin pre-routes.
usage: python gen_pcb.py            -> writes board (unrouted signals) + DSN for Freerouting
"""
import os, sys, json, uuid
sys.path.insert(0, os.path.dirname(__file__))
import wx
wx.DisableAsserts()          # never pop wxWidgets debug dialogs from a script
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
import design as D
from sexp import FPDIR

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hw"))
NS = uuid.UUID("6f1d2c1e-0000-4000-8000-00000000f1c0")
OX, OY = 100.0, 50.0
BW, BH = 100.0, 80.0


def pt(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


# ---------------------------------------------------------------- placement (x, y, rot, layer)
PL = {
    # 120 A loop, top band: BATT- lug, two MOSFETs in series, LOAD- lug, flyback diode, LOAD+ lug
    "J2": (11, 10, 0), "Q1": (22, 12.54, 90), "Q3": (28.3, 12.54, 90), "J6": (37, 10, 0), "D2": (47, 10, 180), "J5": (57, 10, 0),
    # fuse row: BATT+ stud, (MIDI fuse bolted across), fuse stud B, shunt
    "J1": (11, 27, 0), "J14": (41, 27, 0), "R1": (51, 27, 0),
    "D3": (41, 19, 0), "C18": (63.5, 20, 270),
    # charger branch
    "K1": (77.5, 31, 180), "F1": (85.4, 20, 0),
    "J3": (91, 13, 0), "J4": (91, 30, 0),
    "D1": (83, 31, 90), "Q2": (83, 25.5, 0), "R3": (83, 35.2, 0),
    # measurement (below the shunt)
    "R4": (49.6, 32.2, 270), "R5": (52.4, 32.2, 270), "C1": (51, 35.6, 0),
    "U2": (51, 40, 0),
    "R6": (18.6, 30.5, 0), "C2": (46, 39.5, 90), "C3": (56, 39.5, 90),
    "R7": (59.5, 38.5, 0), "R8": (59.5, 40.5, 0), "R9": (59.5, 42.5, 0),
    # gate drive (driver + one-shot mid-board; gate resistors and NTC at the MOSFET)
    "U6": (51, 48.5, 0), "R12": (23.6, 18.6, 180), "R13": (20.5, 18.6, 0), "C9": (47.5, 47, 90),
    "D6": (47.5, 51.5, 90), "R10": (44.5, 51, 90), "R11": (44.5, 46.5, 90), "J13": (38, 44.5, 0),
    "U5": (41, 54.5, 0), "R14": (46, 56, 0), "C10": (46, 58, 0), "C11": (37, 54.5, 90),
    "R15": (37, 58.5, 0), "R16": (41, 58.5, 0), "TH1": (26.7, 18.6, 0), "R24": (23.6, 20.3, 0), "C17": (26.7, 20.3, 0),
    # second MOSFET: driver next to the first one, gate resistors at Q3
    "U8": (57.7, 48.5, 0), "C20": (54.6, 47.4, 90), "R32": (57.7, 52, 0), "R30": (29.8, 18.6, 0), "R31": (32.9, 18.6, 0),
    # supply
    "D4": (64.4, 32.5, 90), "D5": (32.5, 72.5, 90),
    # buck (LMR51430): the input caps C19 (100 nF) and C5 (10 uF) sit side by side right at the VIN and GND
    # pins and straddle the SW track, so the hot loop closes on the top layer. L1 follows, then C7/C8.
    # FB divider R28/R29 on the quiet side next to FB, boot cap C6 below the input caps.
    "C4": (75, 38, 90), "U4": (82, 40.3, 180), "C19": (84.85, 40.3, 270), "C5": (86.8, 40.3, 270),
    "C6": (84.3, 43.6, 0), "R28": (78.0, 37.75, 180), "R29": (78.0, 39.35, 180),
    "L1": (90.4, 40.3, 0), "C7": (93.8, 38, 90), "C8": (95.9, 38, 90),
    # MCU (C13/C14 decouple right at the module's 3V3 pin)
    "U1": (15, 57, 0), "C13": (2.3, 52, 90), "C14": (4.2, 52, 90), "R17": (28, 49, 0), "C12": (28, 51, 0),
    "SW1": (30, 56, 90), "SW2": (30, 64, 90),
    "J7": (5, 39.5, 90),
    "J8": (41, 76.0, 0), "U7": (41, 66.5, 0), "R18": (35.5, 68, 90), "R19": (46.5, 68, 90),
    "D8": (20, 36.29, 270), "D9": (23.3, 36.29, 270), "D10": (24.83, 37.81, 270),
    "R25": (28, 35, 0), "R26": (28, 37, 0), "R27": (28, 39, 0),
    # CAN + NFC
    "J9": (55, 71.5, 0), "J10": (77.5, 71.5, 0),
    "U3": (72, 50, 0), "C15": (67.4, 50, 90), "D7": (72, 56.5, 0), "R20": (77, 56.5, 0),
    "JP1": (84, 51, 0),
    "J11": (89.9, 46, 270),
    "R21": (93.8, 51, 90), "R22": (96.3, 51, 90),
    # test points
    "TP1": (19, 23.5), "TP2": (46.6, 35.6), "TP3": (55.4, 35.6), "TP4": (16.2, 19.2), "TP5": (96, 44),
    "TP6": (95, 61), "TP7": (97, 65), "TP8": (5, 35.2), "TP9": (50.5, 56.5),
    "H1": (3.5, 3.5), "H2": (96.5, 3.5), "H3": (3.5, 76.5), "H4": (96.5, 76.5),
}

# copper pours: (net, layers, polygon pts, priority)
ZONES = [
    ("VBAT_RAW", "FB", [(5.5, 21.5), (20.6, 21.5), (20.6, 25.5), (18.2, 25.5), (18.2, 32.5), (5.5, 32.5)], 5),
    ("VBAT_F", "FB", [(35.5, 21.5), (36.6, 21.5), (36.6, 17), (40.6, 17), (40.6, 21.5), (49.5, 21.5), (49.5, 29),
                      (46.5, 29), (46.5, 32.5), (35.5, 32.5)], 5),
    ("VNODE", "FB", [(48.4, 4), (62, 4), (62, 8.8), (79.5, 8.8), (79.5, 13.2), (66.8, 13.2), (66.8, 19.2), (62, 19.2),
                     (62, 28.4), (67, 28.4), (67, 31.4), (58.5, 31.4), (58.5, 29), (52.5, 29), (52.5, 16),
                     (48.4, 16)], 5),
    ("CHG_K", "FB", [(67.5, 14.2), (83.4, 14.2), (83.4, 21.6), (67.5, 21.6)], 5),
    ("CHG_P", "FB", [(84.6, 7), (97, 7), (97, 22), (84.6, 22)], 5),
    # Q1 drain -> Q3 source
    ("LOAD_M", "FB", [(23.4, 4), (28.9, 4), (28.9, 8.5), (26.8, 8.5), (26.8, 16), (23.4, 16), (23.4, 11.1), (21.9, 11.1),
                      (21.9, 8.9), (23.4, 8.9)], 5),
    # Q3 drain -> LOAD- lug and flyback diode
    ("LOAD_N", "FB", [(29.8, 4), (45.4, 4), (45.4, 16), (29.8, 16), (29.8, 11.1), (28.2, 11.1), (28.2, 8.9), (29.8, 8.9)], 5),
    ("GND", "F", [(0.4, 0.4), (BW - 0.4, 0.4), (BW - 0.4, BH - 0.4), (0.4, BH - 0.4)], 0),
    ("GND", "B", [(0.4, 0.4), (BW - 0.4, 0.4), (BW - 0.4, BH - 0.4), (0.4, BH - 0.4)], 0),
]

# no foreign tracks may cut the main-current pours (both layers); (x0, y0, x1, y1)
KEEPOUTS = [(5, 4, 20.5, 16), (23.6, 4, 26.8, 16), (30, 4, 45.4, 16), (48.4, 4, 62, 16), (62, 8.8, 79.5, 13.2), (54.8, 16, 62, 29),
            (36, 22, 47.2, 29), (36, 29, 46.5, 32.5), (36.6, 17, 40.6, 22), (67.5, 14.2, 83.4, 21.6), (84.6, 7, 97, 22),
            (5.5, 21.5, 18.2, 32.5), (62, 13.2, 66.8, 19.2), (58.5, 28.4, 67, 31.4)]

# bottom layer only: no tracks under the buck, so its ground plane stays in one piece; (x0, y0, x1, y1)
B_KEEPOUTS = [(76.2, 36.0, 97.6, 42.7), (79.5, 42.7, 88.0, 44.5)]

NETCLASS = {
    "Power": ["VIN_PROT", "VDRV", "VDRV_IN", "RLY_N", "GATE", "DRV_OUT", "GATE2", "DRV2_OUT", "BUCK_SW", "BUCK_BST"],
    "HighCurrent": ["VBAT_RAW", "VBAT_F", "VNODE", "CHG_K", "CHG_P", "LOAD_N", "LOAD_M"],
}


def load_nc_nets():
    """(ref, pin) -> 'unconnected-(...)' net names taken from the schematic netlist export."""
    from sexp import parse, find, first
    path = os.path.join(HW, "ir_node.net")
    out = {}
    if os.path.exists(path):
        n = parse(open(path, encoding="utf8").read())
        for nt in find(first(n, "nets"), "net"):
            name = str(first(nt, "name")[1])
            if name.startswith("unconnected-"):
                for nd in find(nt, "node"):
                    out[(str(first(nd, "ref")[1]), str(first(nd, "pin")[1]))] = name
    return out


NCNETS = load_nc_nets()


def write_project():
    pro = {
        "meta": {"filename": "ir_node.kicad_pro", "version": 3},
        "board": {"design_settings": {
            "rules": {"min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.6,
                      "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.13,
                      "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25,
                      "min_hole_to_hole": 0.5, "min_silk_clearance": 0.0, "min_text_height": 0.8,
                      "min_text_thickness": 0.08},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore",
                                "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore"},
            "defaults": {"zones": {"min_clearance": 0.3}},
        }},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.7, "via_drill": 0.3,
                 "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
                 "diff_pair_via_gap": 0.25, "priority": 2147483647, "pcb_color": "rgba(0, 0, 0, 0.000)",
                 "schematic_color": "rgba(0, 0, 0, 0.000)", "bus_width": 12, "wire_width": 6, "line_style": 0},
                {"name": "Power", "clearance": 0.2, "track_width": 0.5, "via_diameter": 0.8, "via_drill": 0.4,
                 "priority": 1, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"},
                {"name": "HighCurrent", "clearance": 0.3, "track_width": 0.5, "via_diameter": 0.8, "via_drill": 0.4,
                 "priority": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"},
            ],
            "meta": {"version": 4},
            "netclass_patterns": [{"netclass": c, "pattern": "/" + n} for c, ns in NETCLASS.items() for n in ns],
        },
    }
    with open(os.path.join(HW, "ir_node.kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)


def build(gnd_zones=True):
    write_project()
    path = os.path.join(HW, "ir_node.kicad_pcb")
    if os.path.exists(path):
        os.remove(path)
    b = pcbnew.NewBoard(path)
    ds = b.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.SetBoardThickness(FromMM(1.6))

    # outline
    r = pcbnew.PCB_SHAPE(b)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(pt(0, 0)); r.SetEnd(pt(BW, BH))
    r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(FromMM(0.1))
    b.Add(r)

    nets = {}

    def net(name):
        if name not in nets:
            ni = pcbnew.NETINFO_ITEM(b, "/" + name)
            b.Add(ni)
            nets[name] = ni
        return nets[name]

    def rawnet(name):
        if name not in nets:
            ni = pcbnew.NETINFO_ITEM(b, name)
            b.Add(ni)
            nets[name] = ni
        return nets[name]

    missing = []
    for p in D.PARTS:
        lib, name = p["fp"].split(":")
        fp = pcbnew.FootprintLoad(os.path.join(HW if lib == "IRNode" else FPDIR, lib + ".pretty"), name)
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(NS, "sym:%s:%d" % (p["ref"], 1)))))
        for k in ("LCSC", "MPN"):
            if p[k.lower()]:
                fp.SetField(k, p[k.lower()])
                fp.GetFieldByName(k).SetVisible(False)
        if p["asm"] == "none":
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        padnums = set(pd.GetNumber() for pd in fp.Pads())
        for pin, n in p["pins"].items():
            if pin not in padnums:
                missing.append((p["ref"], pin))
        for pd in fp.Pads():
            n = p["pins"].get(pd.GetNumber())
            if n:
                pd.SetNet(net(n))
            elif (p["ref"], pd.GetNumber()) in NCNETS:      # keep schematic parity for no-connect pins
                pd.SetNet(rawnet(NCNETS[(p["ref"], pd.GetNumber())]))
        if p["ref"] not in PL:
            raise SystemExit("no placement for " + p["ref"])
        pl = PL[p["ref"]]
        if p["ref"] == "U1":          # radio is never enabled: waive the antenna keep-out
            for z in list(fp.Zones()):
                fp.Remove(z)
            for pd in list(fp.Pads()):   # drop the 0.2 mm thermal vias (below JLC standard drill); SMD pad 41 stays
                if pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and ToMM(pd.GetDrillSize().x) < 0.3:
                    fp.Remove(pd)
            for g in list(fp.GraphicalItems()):
                if g.GetLayer() == pcbnew.F_CrtYd:
                    fp.Remove(g)
            cr = pcbnew.PCB_SHAPE(fp)
            cr.SetShape(pcbnew.SHAPE_T_RECT); cr.SetLayer(pcbnew.F_CrtYd); cr.SetWidth(FromMM(0.05))
            cr.SetStart(VECTOR2I(FromMM(-9.25), FromMM(-13.0))); cr.SetEnd(VECTOR2I(FromMM(9.25), FromMM(13.0)))
            fp.Add(cr)
        b.Add(fp)
        fp.SetPosition(pt(pl[0], pl[1]))
        if len(pl) > 2 and pl[2]:
            fp.SetOrientationDegrees(pl[2])
        fp.Value().SetVisible(False)
        if p["ref"] == "C13":        # its label would run off the board edge
            fp.Reference().SetPosition(pt(pl[0] + 0.9, pl[1] + 2.9))
            fp.Reference().SetTextAngleDegrees(0)
    if missing:
        raise SystemExit("symbol pins without footprint pads: %s" % missing)

    add_zones(b, net, gnd=False)
    areas = [("HC_keepout_%d" % i, r, (pcbnew.F_Cu, pcbnew.B_Cu)) for i, r in enumerate(KEEPOUTS)]
    areas += [("buck_keepout_%d" % i, r, (pcbnew.B_Cu,)) for i, r in enumerate(B_KEEPOUTS)]
    for name, (x0, y0, x1, y1), layers in areas:
        for L in layers:
            z = pcbnew.ZONE(b)
            z.SetIsRuleArea(True)
            z.SetLayer(L)
            z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
            try:
                z.SetDoNotAllowCopperPour(False)
            except AttributeError:
                pass
            ol = z.Outline(); ol.NewOutline()
            for (x, y) in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
                ol.Append(pt(x, y))
            ol.Outline(0).SetClosed(True)
            z.SetZoneName(name)
            b.Add(z)
    if gnd_zones:
        add_zones(b, net, gnd=True)
    kelvin(b, nets)
    buck(b, nets)
    jx, jy = padxy(b, "J11", "2")      # J11 GND pin: a via of its own keeps both thermal spokes on a live pour
    via(b, nets, "GND", jx - 1.6, jy, d=0.7, drill=0.3)
    stitch(b, nets)
    silk(b)
    return b, nets


SOLID_GND_PADS = {("J2", "1"), ("J4", "1"), ("Q1", "3"), ("J8", "S1")}


def add_zones(b, net, gnd):
    for (n, layers, poly, prio) in ZONES:
        if (n == "GND") != gnd:
            continue
        for L in layers:
            z = pcbnew.ZONE(b)
            z.SetLayer(pcbnew.F_Cu if L == "F" else pcbnew.B_Cu)
            z.SetNet(net(n))
            z.SetAssignedPriority(prio)
            ol = z.Outline()
            ol.NewOutline()
            for (x, y) in poly:
                ol.Append(pt(x, y))
            ol.Outline(0).SetClosed(True)
            hc = n != "GND"
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if hc else pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetLocalClearance(FromMM(0.4 if hc else 0.3))
            z.SetMinThickness(FromMM(0.25))
            z.SetThermalReliefGap(FromMM(0.3))
            z.SetThermalReliefSpokeWidth(FromMM(0.5))
            z.SetIsFilled(False)
            z.SetZoneName(n + "_" + L)
            b.Add(z)


def padpos(b, ref, netname):
    fp = b.FindFootprintByReference(ref)
    for pd in fp.Pads():
        if pd.GetNetname() == "/" + netname:
            return ToMM(pd.GetPosition().x) - OX, ToMM(pd.GetPosition().y) - OY
    raise KeyError((ref, netname))


def track(b, nets, netname, pts, w=0.25, layer=pcbnew.F_Cu, lock=True):
    for (a, c) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetWidth(FromMM(w)); t.SetLayer(layer)
        t.SetNet(nets[netname]); t.SetLocked(lock)
        b.Add(t)


def kelvin(b, nets):
    """Sense traces leave the middle of the INSIDE edge of each shunt pad, run down between the pads and go straight
    to the filter resistors. This is the tap point the shunt's datasheet
    specifies. The pours stop short of it, so no load current flows past the tap: at 0.5 mOhm, even a small
    piece of copper inside the measurement shows up as a gain error."""
    sx1, sy = padpos(b, "R1", "VBAT_F")
    sx2, _ = padpos(b, "R1", "VNODE")
    mid = (sx1 + sx2) / 2
    ax, ay = padpos(b, "R4", "VBAT_F")
    bx, by = padpos(b, "R5", "VNODE")
    track(b, nets, "VBAT_F", [(sx1 + 1.3, sy), (mid - 0.28, sy), (mid - 0.28, sy + 2.6), (ax, sy + 3.7), (ax, ay)], w=0.2)
    track(b, nets, "VNODE", [(sx2 - 1.3, sy), (mid + 0.28, sy), (mid + 0.28, sy + 2.6), (bx, sy + 3.7), (bx, by)], w=0.2)


def padxy(b, ref, num):
    for pd in b.FindFootprintByReference(ref).Pads():
        if pd.GetNumber() == num:
            return ToMM(pd.GetPosition().x) - OX, ToMM(pd.GetPosition().y) - OY
    raise KeyError((ref, num))


def via(b, nets, netname, x, y, d=0.8, drill=0.4):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt(x, y)); v.SetWidth(pcbnew.F_Cu, FromMM(d)); v.SetDrill(FromMM(drill))
    v.SetNet(nets[netname]); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetLocked(True)
    b.Add(v)


def buck(b, nets):
    """The 3V3 buck, drawn by hand. C19 and C5 sit directly on the VIN and GND pins with the SW track
    passing between their pads, so the hot loop is a few millimetres of top copper. SW then runs
    straight into L1, and L1 into C7/C8. The ground pocket this encloses drops to the bottom plane
    through three vias, and the bottom layer under the buck is kept free of tracks (B_KEEPOUTS).
    EN is tied to VIN by a link between the pin rows and carries on left to C4, which is where the
    supply from D4 arrives. The boot cap C6 reaches SW at L1's pad."""
    vx, vy = padxy(b, "U4", "3")         # VIN
    ex, ey = padxy(b, "U4", "5")         # EN
    sx, sy = padxy(b, "U4", "2")         # SW
    gx, gy = padxy(b, "U4", "1")         # GND
    bx, by = padxy(b, "U4", "6")         # CB
    hx, _ = padxy(b, "C19", "1")         # 100 nF, VIN end above the SW track, GND end below it
    cx, cy = padxy(b, "C5", "1")         # C5 VIN end
    kx, ky = padxy(b, "C5", "2")         # C5 GND end
    lx, ly = padxy(b, "L1", "1")         # L1 SW end
    ox, oy = padxy(b, "L1", "2")         # L1 3V3 end
    ix, iy = padxy(b, "C4", "1")         # C4 VIN end
    p1x, p1y = padxy(b, "C6", "1")       # boot cap, CB end
    p2x, p2y = padxy(b, "C6", "2")       # boot cap, SW end
    ux = PL["U4"][0]                     # centre line between the two pin rows
    # hot loop
    track(b, nets, "VIN_PROT", [(vx, vy), (hx, vy), (cx - 0.6, cy + 0.2)], w=0.4)
    track(b, nets, "GND", [(gx, gy), (hx, gy), (kx - 0.6, ky - 0.2)], w=0.4)
    track(b, nets, "BUCK_SW", [(sx, sy), (hx - 0.85, sy)], w=0.4)
    track(b, nets, "BUCK_SW", [(hx - 0.85, sy), (cx - 0.85, sy)], w=0.2)     # neck between the 0603 pads
    track(b, nets, "BUCK_SW", [(cx - 0.85, sy), (lx, ly)], w=0.8)
    # ground pocket -> bottom plane
    for (x, y, frm) in [(hx + 0.45, gy + 0.95, (hx, gy)), (hx - 0.65, gy + 0.95, (hx, gy)), (gx, gy + 1.1, (gx, gy))]:
        track(b, nets, "GND", [frm, (x, y)], w=0.4)
        via(b, nets, "GND", x, y)
    # supply in, EN
    track(b, nets, "VIN_PROT", [(ex, ey), (ux, ey), (ux, vy), (vx, vy)], w=0.3)
    track(b, nets, "VIN_PROT", [(ex, ey), (ix + 1.0, ey), (ix + 0.3, iy)], w=0.4)
    # boot cap
    track(b, nets, "BUCK_BST", [(bx, by), (bx, by + 1.05), (bx + 1.3, p1y), (p1x, p1y)], w=0.3)
    track(b, nets, "BUCK_SW", [(p2x, p2y), (lx - 1.2, p2y), (lx, p2y - 1.2), (lx, ly + 1.5)], w=0.3)
    # output: L1 -> C7 -> C8, and the output caps' ground ends straight down to the bottom plane
    ax, ay = padxy(b, "C7", "1")
    track(b, nets, "+3V3", [(ox, ay), (ax, ay), padxy(b, "C8", "1")], w=0.6)
    for ref in ("C7", "C8"):
        zx, zy = padxy(b, ref, "2")
        track(b, nets, "GND", [(zx, zy), (zx, zy - 1.3)], w=0.4)
        via(b, nets, "GND", zx, zy - 1.3)


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def stitch(b, nets, pitch=2.5, margin=1.0):
    """Via-stitch the top and bottom copies of every high-current pour."""
    obstacles = []
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            bb = pd.GetBoundingBox()
            obstacles.append((ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY))
    for t in b.GetTracks():
        x1, y1 = ToMM(t.GetStart().x) - OX, ToMM(t.GetStart().y) - OY
        x2, y2 = ToMM(t.GetEnd().x) - OX, ToMM(t.GetEnd().y) - OY
        obstacles.append((min(x1, x2) - 0.3, min(y1, y2) - 0.3, max(x1, x2) + 0.3, max(y1, y2) + 0.3))
    count = 0
    for (n, layers, poly, prio) in ZONES:
        if n == "GND" or layers != "FB":
            continue
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        y = min(ys) + margin
        while y <= max(ys) - margin:
            x = min(xs) + margin
            while x <= max(xs) - margin:
                ok = all(inside(poly, x + dx, y + dy) for dx in (-margin, margin) for dy in (-margin, margin))
                ok = ok and not any(o[0] - 0.9 < x < o[2] + 0.9 and o[1] - 0.9 < y < o[3] + 0.9 for o in obstacles)
                if ok:
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(pt(x, y)); v.SetWidth(pcbnew.F_Cu, FromMM(0.8)); v.SetDrill(FromMM(0.4))
                    v.SetNet(nets[n]); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetLocked(True)
                    b.Add(v)
                    count += 1
                x += pitch
            y += pitch
    print("stitching vias:", count)


def silk(b):
    def txt(s, x, y, size=1.2, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
        b.Add(t)
    for ref, label, dx, dy in [("J1", "BATT+", 0, -6.4), ("J2", "BATT-", 0, 6.2), ("J3", "CHG+", 0, -7.3), ("J4", "CHG-", 0, -6.3),
                               ("J5", "LOAD+", 0, 6.2), ("J6", "LOAD-", 0, 6.2), ("J14", "FUSE", 0, 6.6)]:
        x, y = PL[ref][0], PL[ref][1]
        txt(label, x + dx, y + dy, 1.3)
    txt("FRC BATTERY IR NODE  rev B 120A", 22, 78.3, 1.3)
    txt("F2: 50A MIDI FUSE BOLTS HERE", 26, 27, 1.0)
    txt("F1 10A", 85.4, 23.6, 0.9)
    txt("CAN A", 55, 61.5, 1.0); txt("CAN B", 77.5, 61.5, 1.0)
    txt("TERM", 84, 47, 0.9); txt("NFC", 95, 47.3, 0.9); txt("TSW", 38, 48.3, 0.9)
    txt("RST", 30, 60, 0.8); txt("BOOT", 30, 68, 0.8)


if __name__ == "__main__":
    b, nets = build()
    pcbnew.SaveBoard(os.path.join(HW, "ir_node.kicad_pcb"), b)
    print("placed", len(D.PARTS), "footprints,", len(nets), "nets")
