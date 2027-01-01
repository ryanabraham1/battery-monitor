"""Place the board and lay everything that matters by hand: planes, pours, USB, CAN, shunt sense, buck, gate drive.

Imported by route.py, which autoroutes the remaining slow signals, adds stitching and silkscreen and saves the board.

Layers   F.Cu   parts, signals, high-current pours (2 oz)
         In1    GND, unbroken under every signal (1 oz)
         In2    +3V3 plane under the logic, high-current pours under the power parts (1 oz)
         B.Cu   slow signals, GND, high-current pours (2 oz)
"""
import os, sys, json, uuid, math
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
BW, BH = 100.0, 90.0
F, I1, I2, B_ = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
LAYER = {"F": F, "1": I1, "2": I2, "B": B_}


def pt(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


# ---------------------------------------------------------------- placement (x, y, rot)
PL = {
    # pulse loop, top band: BATT- lug, MOSFET, LOAD- lug, LOAD+ lug. Every joint is a few mm of full-width copper
    "J2": (11, 13.8, 0), "Q1": (27, 13, 0), "J6": (39.5, 13, 0), "J5": (57, 13, 0), "D2": (47.5, 20.6, 180),
    # fuse row: BATT+ stud, (MIDI fuse bolted across), fuse stud B, shunt
    "J1": (11, 31.5, 0), "J14": (41, 31.5, 0), "R1": (52.5, 31.5, 0),
    "D3": (41.5, 40, 0), "C18": (63.5, 28.6, 270),        # its can is GND: kept a full lug length away from LOAD+
    # charger branch
    "K1": (77.5, 34.5, 180), "F1": (85.4, 23.5, 0), "J3": (91.5, 15, 0), "J4": (91.5, 34, 0),
    "D1": (83, 34.7, 90), "Q2": (83, 28.9, 270), "R3": (85.9, 29.6, 270),
    # gate drive, beside the MOSFET gate
    "R12": (24.5, 20.5, 180), "R13": (21, 20.5, 180), "U6": (29.5, 22.6, 180), "C9": (33.4, 23.4, 0), "TP4": (22.7, 22.9),
    # thermistors: MOSFET drain, shunt, battery stud / fuse, charger fuse + relay
    "TH1": (29.5, 19.6, 0), "TH2": (52.5, 26.6, 0), "TH3": (13.5, 39.6, 0), "TH4": (87.2, 26.8, 0),
    # measurement, straight below the shunt
    "R4": (51.7, 38, 270), "R5": (53.3, 38, 270), "C1": (52.5, 40.4, 0), "U2": (53.6, 44.4, 90),
    "C3": (56.2, 40.4, 0), "C2": (57.5, 43.3, 0), "R9": (52.6, 49.8, 90), "R7": (54.2, 49.8, 90), "R8": (55.8, 49.8, 90),
    "R6": (47.3, 38.3, 270), "TP1": (47.6, 26.4), "TP8": (8.5, 41.4), "TP2": (49.9, 40.4), "TP3": (55.2, 38.5),
    # 12 V gate rail and thermostat
    "J13": (31.5, 46, 0), "R11": (38.6, 47.5, 90), "R10": (40.2, 47.5, 90), "D6": (42.8, 47.5, 90),
    # pulse one-shot
    "U5": (36, 58, 0), "C11": (36.9, 54.9, 180), "C10": (41, 57.7, 0), "R14": (41, 56.1, 180), "R16": (41, 59.4, 0),
    "R15": (31.9, 59.3, 270), "TP9": (45.6, 61.5),
    # buck converter, arranged like figure 25 of the AP6320x datasheet
    "D4": (64.4, 37.4, 90), "U4": (74, 45, 0), "C5": (74, 48.2, 0), "C4": (74, 50.7, 0), "C6": (75.3, 41.9, 0),
    "R28": (70.3, 44.05, 0), "C23": (70.3, 42.5, 0), "R29": (70.3, 40.95, 180), "L1": (79.2, 45, 0), "C7": (79.3, 48.7, 180), "C8": (79.3, 50.7, 180),
    "TP5": (83.1, 46.5),
    # MCU: antenna flush with the left board edge, USB straight below, everything else to the right and above
    "U1": (12.75, 66, 90), "C14": (8.1, 76.9, 180), "C13": (8.0, 78.7, 180), "R17": (10.6, 77.7, 90), "C12": (12.1, 77.7, 270),
    "SW1": (13.3, 85.9, 0), "R30": (23.2, 54.2, 270), "C19": (24.8, 54.2, 90), "SW2": (22.5, 49.6, 0), "J7": (10, 48.5, 90),
    "R24": (7.2, 54.2, 270), "C17": (8.7, 54.2, 90), "C20": (10.2, 54.2, 90), "R31": (11.7, 54.2, 270),
    "R32": (28.7, 68.9, 180), "C21": (28.7, 70.4, 0), "C22": (28.7, 71.9, 0), "R33": (28.7, 73.4, 180),
    "R25": (13.6, 77.6, 90), "R26": (15.1, 77.6, 90), "R27": (16.6, 77.6, 90),
    "D8": (13.3, 80.9, 270), "D9": (15.1, 80.9, 270), "D10": (16.9, 80.9, 270),
    # USB
    "J8": (23.4, 86, 0), "U7": (23.4, 78.4, 90), "R18": (19.5, 79, 90), "R19": (27.2, 79, 90), "D5": (30.3, 79.5, 270),
    # CAN: jack A -> D7 -> choke -> D11 -> jack B on one line; transceiver and split termination behind the choke
    "J9": (41, 81.5, 0), "J10": (63.5, 81.5, 0), "D7": (45, 71.35, 0), "D11": (59.3, 71.35, 0), "FL1": (52.5, 69.8, 90),
    "U3": (52.5, 62.6, 270), "C15": (52.5, 58.1, 0), "JP1": (57, 65.2, 0), "R20": (62.3, 65.35, 270), "R34": (62.3, 68.6, 90), "C24": (64.9, 66.97, 0),
    # NFC
    "J11": (90, 50, 270), "R21": (95.2, 52.5, 90), "R22": (96.8, 52.5, 90),
    "H1": (4.5, 4.5), "H2": (95.5, 4.5), "H3": (4.5, 85.5), "H4": (95.5, 85.5),       # 2 mm of board left outside each hole
}

# Slot for the body of the MIDI fuse (16 x 12 mm), so its blades lie flat on the two stud pads
CUTOUT = (17.4, 24.9, 34.6, 38.1)
CUT_R = 1.0

# High-current pours, on F, In2 and B together unless a layer is named. They run out to the board edge under each + lug's wire, so a
# ring terminal or its barrel can only ever touch its own net: there is no GND copper or via within reach.
HC = [
    ("VBAT_RAW", [(0.5, 24.1), (16.9, 24.1), (16.9, 38.75), (0.5, 38.75)], "F"),          # carries no current on the board: lug, fuse blade and pad are one stack
    ("VBAT_RAW", [(3.6, 24.5), (16.9, 24.5), (16.9, 38.4), (3.6, 38.4)], "B"),
    ("VBAT_F", [(35.1, 25), (49.9, 25), (49.9, 37.8), (40.9, 37.8), (40.9, 41.3), (37.9, 41.3), (37.9, 37.8), (35.1, 37.8)], "FB"),
    ("VBAT_F", [(38, 25), (49.9, 25), (49.9, 37.6), (38, 37.6)], "2"),                  # leaves a lane beside the slot for the gate pulse
    ("VNODE", [(49, 0.5), (65, 0.5), (65, 12.3), (79.8, 12.3), (79.8, 16.7), (66.8, 16.7), (66.8, 28.3), (61.9, 28.3), (61.9, 33.6),
               (67, 33.6), (67, 36.7), (58.6, 36.7), (58.6, 35.4), (55.1, 35.4), (55.1, 22.7), (49, 22.7)]),
    ("LOAD_N", [(23.5, 0.5), (48, 0.5), (48, 14), (46, 14), (46, 22.7), (42.4, 22.7), (42.4, 18.5), (23.5, 18.5)]),
    ("CHG_K", [(67.5, 17.7), (84, 17.7), (84, 25.3), (67.5, 25.3)]),
    ("CHG_P", [(85, 8.5), (99.5, 8.5), (99.5, 25.3), (85, 25.3)]),
]
# F.Cu-only pours
TOPPOUR = [
    ("VIN_PROT", [(63, 37.7), (75.8, 37.7), (75.8, 33), (79.2, 33), (79.2, 35), (84.2, 35), (84.2, 39.4), (67.6, 39.4),
                  (67.6, 44.7), (73.5, 44.7), (73.5, 46.4), (73.2, 46.8), (73.2, 52), (65.5, 52), (63, 48)]),
    ("+3V3", [(79.9, 42.7), (84.4, 42.7), (84.4, 52.2), (79.5, 52.2), (79.5, 47.5), (79.9, 47.5)]),
    ("BUCK_SW", [(74.6, 44.7), (76.1, 44.7), (76.1, 42.5), (75.7, 42.5), (75.7, 41.4), (76.6, 41.4), (78.3, 43.0),
                 (78.3, 46.9), (77.1, 46.9), (76.3, 45.3), (74.6, 45.3)]),
]
PLANE_3V3 = [(0.5, 43), (50.5, 43), (50.5, 38.5), (63, 38.5), (63, 41.5), (99.5, 41.5), (99.5, BH - 0.5), (0.5, BH - 0.5)]
OUTLINE = [(0.5, 0.5), (BW - 0.5, 0.5), (BW - 0.5, BH - 0.5), (0.5, BH - 0.5)]

# areas the autorouter must leave alone on top of the pours (layers, x0, y0, x1, y1)
ROUTE_KEEPOUT = [
    ("FB", 49.7, 28, 55.3, 37), ("F", 50.8, 36.4, 54.2, 41),          # shunt sense pair
    ("FB", CUTOUT[0] - 0.3, CUTOUT[1] - 0.3, CUTOUT[2] + 0.3, CUTOUT[3] + 0.3),
    ("F", 69, 40, 79.8, 49.6), ("B", 74, 41, 79.2, 47.6),             # buck: FB and switch node
    ("F", 21.9, 75.6, 24.9, 81), ("F", 40.6, 69.8, 42.8, 84.4),       # USB, CAN down to J9
    ("F", 40.6, 69.8, 64.2, 73), ("F", 61.9, 69.8, 64.2, 84.4), ("F", 50.5, 64, 56.5, 69.8),      # CAN across to J10, choke to transceiver
    ("FB", 16, 5, 23.3, 18.6),                                        # MOSFET source copper
]

NETCLASS = {
    "Power": ["VIN_PROT", "VDRV", "VDRV_IN", "RLY_N", "GATE", "DRV_OUT", "BUCK_SW", "BUCK_BST", "VBUS_USB"],
    "HighCurrent": sorted({h[0] for h in HC}),
    "USB_90R": ["USB_DP", "USB_DM"],
    "CAN_120R": ["CANH", "CANL", "CANH_T", "CANL_T"],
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
    def cls(name, prio, clr, w, via=0.7, drill=0.3, dw=0.2, dg=0.25):
        return {"name": name, "clearance": clr, "track_width": w, "via_diameter": via, "via_drill": drill,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": dw, "diff_pair_gap": dg, "diff_pair_via_gap": 0.25,
                "priority": prio, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "bus_width": 12, "wire_width": 6, "line_style": 0}
    pro = {
        "meta": {"filename": "ir_node.kicad_pro", "version": 3},
        "board": {"design_settings": {
            "rules": {"min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.6,
                      "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.15,
                      "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25,
                      "min_hole_to_hole": 0.5, "min_silk_clearance": 0.1, "min_text_height": 0.8,
                      "min_text_thickness": 0.1,
                      "min_resolved_spokes": 1},   # per layer: every thermal pad also ties to three other GND layers
            "rule_severities": {"silk_overlap": "error", "silk_over_copper": "error", "silk_edge_clearance": "ignore",
                                "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore"},
            "defaults": {"zones": {"min_clearance": 0.3}},
        }},
        "net_settings": {
            "classes": [cls("Default", 2147483647, 0.2, 0.25), cls("Power", 1, 0.2, 0.5, 0.8, 0.4),
                        cls("HighCurrent", 0, 0.3, 0.5, 0.8, 0.4),
                        cls("USB_90R", 2, 0.2, 0.25, dw=0.25, dg=0.2), cls("CAN_120R", 3, 0.2, 0.2, dw=0.2, dg=0.5)],
            "meta": {"version": 4},
            "netclass_patterns": [{"netclass": c, "pattern": "/" + n} for c, ns in NETCLASS.items() for n in ns],
        },
    }
    with open(os.path.join(HW, "ir_node.kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)


# parts whose KiCad footprint points at a 3D model KiCad does not ship: generated by gen_models.py
MODELS = {"USB_C_Receptacle_HRO_TYPE-C-31-M-12": "usb_c_hro_type-c-31-m-12", "RJ45_Connfly_DS1128-09_Pad1.4mm": "rj45_connfly_ds1128",
          "Relay_SPDT_Omron_G2RL-1-E_NC14": "relay_g2rl-1-e", "R_Shunt_Bourns_CSS2H-3920": "shunt_css2h-3920",
          "Fuse_Littelfuse-NANO2-451_453": "fuse_2410", "SW_Push_1P1T_XKB_TS-1187A": "switch_ts-1187a",
          "L_CommonModeChoke_TDK_ACT1210": "choke_act1210"}
# what is bolted or plugged onto each connector, shown in 3D only: bolts, nuts, ring terminals, fuse, plugs and wire stubs
HARDWARE = {"J1": "hw_J1", "J14": "hw_J14", "J2": "hw_J2", "J3": "hw_J3", "J4": "hw_J4", "J5": "hw_J5", "J6": "hw_J6",
            "J8": "mate_usb", "J9": "mate_rj45", "J10": "mate_rj45", "J11": "mate_nfc", "J13": "mate_tsw"}


def set_model(fp, name, keep=False):
    if not keep:
        fp.Models().clear()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/3d/%s.step" % name
    fp.Models().push_back(m)


class Board:
    def __init__(self):
        write_project()
        self.path = os.path.join(HW, "ir_node.kicad_pcb")
        if os.path.exists(self.path):
            os.remove(self.path)
        b = self.b = pcbnew.NewBoard(self.path)
        ds = b.GetDesignSettings()
        b.SetCopperLayerCount(4)
        ds.SetBoardThickness(FromMM(1.6))
        b.SetLayerType(I1, pcbnew.LT_POWER)
        b.SetLayerType(I2, pcbnew.LT_POWER)
        r = pcbnew.PCB_SHAPE(b)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart(pt(0, 0)); r.SetEnd(pt(BW, BH))
        r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(FromMM(0.1))
        b.Add(r)
        r = pcbnew.PCB_SHAPE(b)
        r.SetShape(pcbnew.SHAPE_T_POLY)
        x0, y0, x1, y1 = CUTOUT
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for cx, cy, a0 in ((x1 - CUT_R, y0 + CUT_R, -90), (x1 - CUT_R, y1 - CUT_R, 0), (x0 + CUT_R, y1 - CUT_R, 90), (x0 + CUT_R, y0 + CUT_R, 180)):
            for k in range(0, 91, 15):
                ch.Append(pt(cx + CUT_R * math.cos(math.radians(a0 + k)), cy + CUT_R * math.sin(math.radians(a0 + k))))
        ch.SetClosed(True)
        r.SetPolyShape(pcbnew.SHAPE_POLY_SET(ch)); r.SetFilled(False)
        r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(FromMM(0.1))
        b.Add(r)
        self.nets = {}
        self.place()

    def net(self, name, raw=False):
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name if raw else "/" + name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def place(self):
        b, missing = self.b, []
        for p in D.BOARD_PARTS:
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
            if name in MODELS:
                set_model(fp, MODELS[name])
            if p["ref"] in HARDWARE:
                set_model(fp, HARDWARE[p["ref"]], keep=True)
            padnums = set(pd.GetNumber() for pd in fp.Pads())
            missing += [(p["ref"], pin) for pin in p["pins"] if pin not in padnums]
            for pd in fp.Pads():
                n = p["pins"].get(pd.GetNumber())
                if n:
                    pd.SetNet(self.net(n))
                elif (p["ref"], pd.GetNumber()) in NCNETS:      # keep schematic parity for no-connect pins
                    pd.SetNet(self.net(NCNETS[(p["ref"], pd.GetNumber())], raw=True))
            if p["ref"] not in PL:
                raise SystemExit("no placement for " + p["ref"])
            pl = PL[p["ref"]]
            b.Add(fp)
            fp.SetPosition(pt(pl[0], pl[1]))
            if len(pl) > 2 and pl[2]:
                fp.SetOrientationDegrees(pl[2])
            fp.Value().SetVisible(False)
        if missing:
            raise SystemExit("symbol pins without footprint pads: %s" % missing)

    # ------------------------------------------------------------ geometry helpers
    def pad(self, ref, num, k=0):
        fp = self.b.FindFootprintByReference(ref)
        hit = [pd for pd in fp.Pads() if pd.GetNumber() == str(num)]
        p = hit[k].GetPosition()
        return ToMM(p.x) - OX, ToMM(p.y) - OY

    def track(self, net, pts, w=0.25, layer=F):
        for a, c in zip(pts, pts[1:]):
            if math.dist(a, c) < 1e-4:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetWidth(FromMM(w)); t.SetLayer(layer)
            t.SetNet(self.net(net)); t.SetLocked(True)
            self.b.Add(t)

    def via(self, net, x, y, d=0.7, h=0.3):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(pt(x, y)); v.SetWidth(FromMM(d)); v.SetDrill(FromMM(h))
        v.SetNet(self.net(net)); v.SetLayerPair(F, B_); v.SetLocked(True)
        self.b.Add(v)

    def zone(self, net, layer, poly, prio, name, clr=0.3, solid=True):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer); z.SetNet(self.net(net)); z.SetAssignedPriority(prio)
        ol = z.Outline(); ol.NewOutline()
        for x, y in poly:
            ol.Append(pt(x, y))
        ol.Outline(0).SetClosed(True)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetLocalClearance(FromMM(clr)); z.SetMinThickness(FromMM(0.25))
        z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetIsFilled(False); z.SetZoneName(name)
        self.b.Add(z)
        return z

    def keepout(self, layers, poly, name):
        for L in layers:
            z = pcbnew.ZONE(self.b)
            z.SetIsRuleArea(True); z.SetLayer(LAYER[L])
            z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False); z.SetDoNotAllowCopperPour(False)
            ol = z.Outline(); ol.NewOutline()
            for x, y in poly:
                ol.Append(pt(x, y))
            ol.Outline(0).SetClosed(True)
            z.SetZoneName(name)
            self.b.Add(z)

    # ------------------------------------------------------------ copper
    def pours(self):
        for n, poly, *ly in HC:
            for L in (ly[0] if ly else "F2B"):
                self.zone(n, LAYER[L], poly, 5, "%s_%s" % (n, L), clr=0.4)
        for n, poly in TOPPOUR:
            self.zone(n, F, poly, 6 if n == "BUCK_SW" else 4, n + "_F", clr=0.25)
        # antenna: the module footprint clears 3 mm either side, this clears the corner above it as well
        self.keepout("F12B", [(0, 44.6), (6.5, 44.6), (6.5, 54.2), (0, 54.2)], "ANTENNA_CLEAR")
        for z in self.b.Zones():
            if z.GetZoneName() == "ANTENNA_CLEAR":
                z.SetDoNotAllowCopperPour(True)
        self.zone("+3V3", I2, PLANE_3V3, 3, "3V3_PLANE", solid=False)

    def gnd(self):
        for L, nm in ((F, "F"), (I1, "PLANE"), (I2, "2"), (B_, "B")):
            self.zone("GND", L, OUTLINE, 0, "GND_" + nm, solid=False)
        for fp in self.b.GetFootprints():            # solid copper to SMD pads and lugs, spokes only where a hand iron has to cope
            for pd in fp.Pads():
                if pd.GetNetname() in ("/GND", "/+3V3"):
                    smd = pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
                    lug = fp.GetReference() in ("J2", "J4") or (fp.GetReference(), pd.GetNumber()) == ("J8", "S1")
                    pd.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL if smd or lug else pcbnew.ZONE_CONNECTION_THERMAL)

    def critical(self):
        """Every net whose geometry matters, in priority order. Nothing here is touched by the autorouter."""
        P, T = self.pad, self.track
        # 1. shunt sense: a tight pair from the middle of each inner pad edge, under the part, to the filter
        x0, y0 = PL["R1"][0], PL["R1"][1]
        for net, s, r, rp in (("VBAT_F", -1, "R4", 1), ("VNODE", 1, "R5", 1)):
            rx, ry = P(r, rp)
            T(net, [(x0 + s * 3.2, y0), (x0 + s * 0.275, y0), (x0 + s * 0.275, ry - 1.2), (rx, ry - 1.2 + abs(rx - x0 - s * 0.275)), (rx, ry)], 0.25)
        for net, r, c, up in (("INA_INP", "R4", 1, 10), ("INA_INN", "R5", 2, 9)):
            a, m, u = P(r, 2), P("C1", c), P("U2", up)
            k = m[1] + 0.5 if net == "INA_INN" else m[1] + 0.45
            T(net, [a, (a[0], m[1]), m, (m[0], k), (u[0], k + abs(u[0] - m[0])), u], 0.2)
        T("INA_INP", [P("TP2", 1), P("C1", 1)], 0.2)
        a = P("R5", 2)
        T("INA_INN", [a, (P("TP3", 1)[0], a[1]), P("TP3", 1)], 0.2)
        u8, c2 = P("U2", 8), P("C2", 1)
        T("INA_VBUS", [u8, (u8[0], c2[1]), c2], 0.2)
        u6, c3 = P("U2", 6), P("C3", 1)
        T("+3V3", [u6, (u6[0], 41.75), (c3[0], 41.75 - (c3[0] - u6[0])), c3], 0.25)
        u7 = P("U2", 7)
        T("GND", [u7, (u7[0], 41.1), (54.35, 40.85)], 0.25); self.via("GND", 54.35, 40.85)
        T("GND", [P("U2", 1), P("U2", 2)], 0.25)

        # 2. USB: one layer, unbroken ground below, 90 ohm (tools/impedance.py), module pin to connector in ~7 mm
        j = PL["J8"][0]
        for net, s, pin, u_top, u_bot, near in (("USB_DM", -1, 13, 6, 1, "B7"), ("USB_DP", 1, 14, 4, 3, "B6")):
            m, a, c, k = P("U1", pin), P("U7", u_top), P("U7", u_bot), P("J8", near)
            T(net, [m, (m[0], 75.55), (a[0], 75.55 + abs(a[0] - m[0])), a, c, (c[0], 80.5)], 0.38)
            T(net, [(c[0], 80.5), (k[0], 80.5 + abs(c[0] - k[0])), k], 0.25)
        b6, a6, a7, b7 = (P("J8", n) for n in ("B6", "A6", "A7", "B7"))
        T("USB_DP", [(b6[0], 80.9), (a6[0], 80.9), a6], 0.2)                       # both plug orientations joined without a via
        T("USB_DM", [b7, (b7[0], 83.0), (a7[0], 83.0), a7], 0.2)
        T("VBUS_USB", [P("U7", 5), (j, 76.05)], 0.4); self.via("VBUS_USB", j, 76.05)
        T("GND", [P("U7", 2), (j, 78.49)], 0.4); self.via("GND", j, 78.49)

        # 3. CAN: one layer, 0.2 mm tracks 0.5 mm apart, jack A -> D7 -> choke tap -> D11 -> jack B. At D7, the choke and D11 the pair opens to ~1.9 mm
        h1, l1, h2, l2 = P("J9", 1), P("J9", 2), P("J10", 1), P("J10", 2)
        yh, yl = 71.0, 71.7
        xh, xl = h1[0] + 0.4, h1[0] + 1.1
        ha, la, hb, lb = P("D7", 1), P("D7", 2), P("D11", 1), P("D11", 2)
        fh, fl = P("FL1", 2), P("FL1", 1)
        up, dn = ha[1], la[1]
        o = up - yh                                       # how far H moves up where the pair opens (negative); L moves down the same way
        T("CANH", [h1, (h1[0], 80.6), (xh, 80.2), (xh, yh + 0.4), (xh + 0.4, yh), (ha[0] - 1.4, yh), (ha[0] - 1.4 - o, up), ha, (48.0, up), (48.0 - o, yh),
                   (50.6 + o, yh), (50.6, up), (54.4, up), (54.4 - o, yh), (hb[0] - 1.4, yh), (hb[0] - 1.4 - o, up), hb, (61.8, up), (61.8 - o, yh), (h2[0] - 0.4, yh), (h2[0], yh + 0.4), h2], 0.2)
        T("CANL", [l1, (l1[0], 80.3), (xl, 80.3 - (xl - l1[0])), (xl, yl + 0.3), (xl + 0.3, yl), (la[0] - 1.4, yl), (la[0] - 1.4 + dn - yl, dn), la, (48.0, dn), (48.0 + dn - yl, yl),
                   (50.6 - dn + yl, yl), (50.6, dn), (54.4, dn), (54.4 + dn - yl, yl), (lb[0] - 1.4, yl), (lb[0] - 1.4 + dn - yl, dn), lb, (61.6, dn), (61.6 + dn - yl, yl), (h2[0] - 1.0, yl), (h2[0] - 0.7, yl + 0.3), (h2[0] - 0.7, 80.3),
                   (h2[0] - 1.15, 80.75), (h2[0] - 1.15, l2[1] - 0.4), (h2[0] - 0.75, l2[1]), l2], 0.2)
        T("CANH", [(fh[0], up), fh], 0.2); T("CANL", [(fl[0], dn), fl], 0.2)
        for r in ("D7", "D11"):
            d3 = P(r, 3); T("GND", [d3, (d3[0] + 1.35, d3[1])], 0.4); self.via("GND", d3[0] + 1.35, d3[1])
        h3, l3, ft, lt = P("U3", 7), P("U3", 6), P("FL1", 3), P("FL1", 4)
        T("CANH_T", [ft, (ft[0], 67.5), (h3[0], 67.5 - (h3[0] - ft[0])), h3], 0.2)
        T("CANL_T", [lt, (lt[0], 67.5), (l3[0], 67.5 - (lt[0] - l3[0])), l3], 0.2)
        # split termination: short taps right behind the transceiver pins
        j1, j2, j3, j4 = (P("JP1", k) for k in (1, 2, 3, 4))
        T("CANH_T", [(h3[0], 66.7), (j1[0] - 1.5, 66.7), j1], 0.2)
        T("CANL_T", [lt, (lt[0], 69.0), (lt[0] + 0.3, 69.3), (j3[0] - (69.3 - j3[1]), 69.3), j3], 0.2)      # between the choke's two pad rows
        a, c, m = P("R20", 1), P("R34", 1), P("C24", 1)
        T("TERM_H", [j2, (a[0] - 0.4, j2[1]), a], 0.25)
        T("TERM_L", [j4, (j4[0] + c[1] - j4[1], c[1]), c], 0.25)
        a, c = P("R20", 2), P("R34", 2)
        T("CAN_MID", [a, c], 0.25); T("CAN_MID", [(a[0], m[1]), m], 0.25)
        T("+3V3", [P("U3", 3), (P("U3", 3)[0], P("C15", 1)[1]), P("C15", 1)], 0.4)
        T("GND", [P("U3", 2), (P("U3", 2)[0], P("C15", 2)[1]), P("C15", 2)], 0.4)

        # 4. buck converter: feedback node 1.5 mm long and away from the switch node, bootstrap direct
        f, a, m, c = P("U4", 1), P("R28", 2), P("C23", 2), P("R29", 1)
        T("BUCK_FB", [f, a, m, c], 0.25)
        a, c = P("U4", 6), P("C6", 1)
        T("BUCK_BST", [a, (a[0], c[1] + 0.9), (c[0], c[1] + 0.9 - (a[0] - c[0])), c], 0.4)
        a = P("R28", 1); m = P("C23", 1); T("+3V3", [a, m], 0.3)
        T("+3V3", [m, (68.2, m[1])], 0.3); self.via("+3V3", 68.2, m[1])

        # 5. gate drive: down the gap between the MOSFET's leads and tab, no layer change
        g, r13, r12, tp = P("Q1", 1), P("R13", 1), P("R12", 2), P("TP4", 1)
        gx = 22.6
        T("GATE", [g, (gx - 0.4, g[1]), (gx, g[1] + 0.4), (gx, 20.5), tp], 0.5)
        T("GATE", [r13, r12], 0.5)
        a, c = P("U6", 5), P("R12", 1)
        T("DRV_OUT", [a, (a[0] - 1.2, a[1]), (c[0], a[1] - (a[0] - 1.2 - c[0])), c], 0.5)
        T("VDRV", [P("U6", 1), P("C9", 1)], 0.5)

        # 6. ESP32 supply pin: 100 nF then 22 uF directly under the pin
        T("+3V3", [P("U1", 2), (P("U1", 2)[0], 75.9), P("C14", 1), P("C13", 1)], 0.6)
        # 7. one-shot timing parts: a 3 mm loop
        a, c = P("U5", 7), P("C10", 1)
        T("OS_RC", [a, c], 0.25); T("OS_RC", [c, P("R14", 2)], 0.25)
        a, c = P("U5", 6), P("C10", 2)
        T("OS_CX", [a, (a[0] + 0.9, a[1]), (a[0] + 0.9 + abs(58.5 - a[1]), 58.5), (c[0] - 0.3, 58.5), (c[0], 58.2), c], 0.2)
        T("+3V3", [P("U5", 8), P("C11", 1)], 0.3)
        a, c = P("U5", 5), P("R16", 1)
        T("LOAD_PULSE", [a, (a[0] + 1.6, a[1]), (a[0] + 1.6 + c[1] - a[1], c[1]), c], 0.25)
        # 8. relay driver and the 12 V feed to the gate rail / from the USB diode
        q1, q3, r3, d1 = P("Q2", 1), P("Q2", 3), P("R3", 1), P("D1", 2)
        T("RELAY_EN", [q1, (r3[0] - (r3[1] - q1[1]), q1[1]), r3], 0.25)
        T("RLY_N", [q3, d1], 0.5)
        r10, d5 = P("R10", 1), P("D5", 1)
        T("VIN_PROT", [(64.3, 47), (64.3, 48.6)], 0.8); self.via("VIN_PROT", 64.3, 48.6, 0.8, 0.4)
        T("VIN_PROT", [(64.3, 48.6), (48.4, 48.6)], 0.6, B_)        # hops over the gate pulse and shunt thermistor lines
        for x in (48.4, 44.4):
            self.via("VIN_PROT", x, 48.6, 0.8, 0.4)
        T("VIN_PROT", [(48.4, 48.6), (44.4, 48.6)], 0.5)
        T("VIN_PROT", [(44.4, 48.6), (41.9, 48.6), (40.2, 50.3), (38.5, 52), (34, 52), (33, 53), (33, 75.8), (31.9, 76.9)], 0.6, B_)
        self.via("VIN_PROT", 40.2, 50.3, 0.8, 0.4); T("VIN_PROT", [(40.2, 50.3), r10], 0.5)
        self.via("VIN_PROT", 31.9, 76.9, 0.8, 0.4); T("VIN_PROT", [(31.9, 76.9), (d5[0] + 0.3, d5[1]), d5], 0.5)
        v, d5 = P("J8", "B4"), P("D5", 2)
        T("VBUS_USB", [v, (v[0], 80.0)], 0.4); self.via("VBUS_USB", v[0], 80.0)
        T("VBUS_USB", [(v[0], 80.0), (30.6, 80.0), (31.8, d5[1])], 0.6, B_)
        self.via("VBUS_USB", 31.8, d5[1], 0.8, 0.4); T("VBUS_USB", [(31.8, d5[1]), d5], 0.5)
        # 9. gate pulse: one-shot output to the driver, and the shunt thermistor out of the sense area
        u, t9 = P("U6", 3), P("TP9", 1)
        gx = (CUTOUT[2] + PL["J14"][0] - 5.3) / 2        # the lane between the fuse slot and stud J14: inner layer, out of reach of the bolt and washer
        T("LOAD_PULSE", [u, (32.3, u[1])], 0.25); self.via("LOAD_PULSE", 32.3, u[1])
        T("LOAD_PULSE", [(32.3, u[1]), (gx - 0.45, u[1]), (gx, u[1] + 0.45), (gx, 39.6)], 0.25, I2); self.via("LOAD_PULSE", gx, 39.6)
        T("LOAD_PULSE", [(gx, 39.6), (gx + 3, 42.6), (43.6, 42.6), (t9[0], 42.6 + t9[0] - 43.6), t9], 0.25, B_)
        # 12 V gate rail the other way round the slot, also on the inner layer
        u, j = P("U6", 1), P("J13", 2)
        gx = (CUTOUT[0] + PL["J1"][0] + 5.3) / 2
        T("VDRV", [u, (32.0, u[1])], 0.5); self.via("VDRV", 32.0, u[1])
        T("VDRV", [(32.0, u[1]), (32.0 - (24.35 - u[1]), 24.35), (gx + 0.4, 24.35), (gx, 24.75), (gx, 39.2), (gx + 2.2, 41.4), (j[0] - (j[1] - 41.4), 41.4), j], 0.3, I2)
        a = P("TH2", 1)
        T("NTC_SHUNT", [a, (50.85, a[1])], 0.25); self.via("NTC_SHUNT", 50.85, a[1])
        T("NTC_SHUNT", [(50.85, a[1]), (50.85, 42.2), (47.1, 45.95), (47.1, 52)], 0.25, B_)
        # 10. the three slow lines that have to get round the fuse slot and the sense area
        a = P("TH1", 1)                                  # inner layer, outside stud J1
        T("NTC_FET", [a, (27.2, a[1])], 0.25); self.via("NTC_FET", 27.2, a[1])
        T("NTC_FET", [(27.2, a[1]), (27.2 - (21.3 - a[1]), 21.3), (5.2, 21.3), (4.0, 22.5), (4.0, 39.5), (5.7, 41.2)], 0.25, I2); self.via("NTC_FET", 5.7, 41.2)
        a = P("TH4", 1)
        T("NTC_CHG", [a, (85.2, a[1])], 0.25); self.via("NTC_CHG", 85.2, a[1])
        T("NTC_CHG", [(85.2, a[1]), (85.2, 72.9), (84.7, 73.4), (34.4, 73.4)], 0.25, B_); self.via("NTC_CHG", 34.4, 73.4)     # x = 85.2: clear of the washer under J4
        c = P("R33", 2); T("NTC_CHG", [(34.4, 73.4), (33.1, 74.7), (c[0] + 1.3, 74.7), c, P("C22", 1)], 0.25)
        a, c = P("TH3", 1), P("R31", 2)                  # between the pins of J7
        if next(p for p in D.PARTS if p["ref"] == "R31")["pins"]["2"] != "NTC_BATT":
            c = P("R31", 1)
        T("NTC_BATT", [a, (11.23, a[1])], 0.25); self.via("NTC_BATT", 11.23, a[1])
        T("NTC_BATT", [(11.23, a[1]), (11.23, 49.9), (13.2, 51.87), (13.2, c[1])], 0.25, B_); self.via("NTC_BATT", 13.2, c[1]); T("NTC_BATT", [(13.2, c[1]), c], 0.25)
        a, c = P("J13", 2), P("D6", 1)
        T("VDRV", [a, (a[0], 50.9)], 0.5, B_); self.via("VDRV", a[0], 50.9)
        T("VDRV", [(a[0], 50.9), (a[0] + 0.35, 51.25), (41.0, 51.25), (c[0], 51.25 - (c[0] - 41.0)), c], 0.4)
        r3, u = P("R3", 1), P("U1", 23)
        self.via("RELAY_EN", 84.45, r3[1] + 0.1); T("RELAY_EN", [(84.45, r3[1] + 0.1), (84.57, r3[1]), r3], 0.25)
        T("RELAY_EN", [(84.45, r3[1] + 0.1), (84.45, r3[1] + 0.7), (84.7, r3[1] + 0.95), (84.7, 72.25), (84.35, 72.6), (36.1, 72.6), (35.6, 72.1), (35.6, u[1])], 0.25, B_); self.via("RELAY_EN", 35.6, u[1])
        T("RELAY_EN", [(35.6, u[1]), u], 0.25)
        # ESP32 ground pad
        cx, cy = P("U1", 41)
        for dx, dy in ((0, 0), (1.2, 1.2), (1.2, -1.2), (-1.2, 1.2), (-1.2, -1.2)):
            self.via("GND", cx + dx, cy + dy)

    # ------------------------------------------------------------ vias
    def obstacles(self):
        """list of (x0, y0, x1, y1, net, kind) boxes for pads, tracks (sampled) and vias"""
        out = [(CUTOUT[0] - 0.3, CUTOUT[1] - 0.3, CUTOUT[2] + 0.3, CUTOUT[3] + 0.3, "slot", "hole")]
        for fp in self.b.GetFootprints():
            for pd in fp.Pads():
                bb = pd.GetBoundingBox()
                out.append((ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY,
                            pd.GetNetname()[1:], "pad" if pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else "hole"))
        for t in self.b.GetTracks():
            x1, y1 = ToMM(t.GetStart().x) - OX, ToMM(t.GetStart().y) - OY
            if t.Type() == pcbnew.PCB_VIA_T:
                r = ToMM(t.GetWidth(F)) / 2
                out.append((x1 - r, y1 - r, x1 + r, y1 + r, t.GetNetname()[1:], "hole"))
                continue
            x2, y2 = ToMM(t.GetEnd().x) - OX, ToMM(t.GetEnd().y) - OY
            w, n = ToMM(t.GetWidth()) / 2, max(1, int(math.dist((x1, y1), (x2, y2)) / 0.2))
            for i in range(n + 1):
                x, y = x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n
                out.append((x - w, y - w, x + w, y + w, t.GetNetname()[1:], "track"))
        return out

    @staticmethod
    def free(obs, x, y, r, net, clr=0.21):
        for (x0, y0, x1, y1, n, kind) in obs:
            dx, dy = max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)
            d = math.hypot(dx, dy)
            need = r + clr if n != net else (r + 0.25 if kind == "hole" else (r * 0.3 if kind == "track" else r + 0.05))
            if d < need:
                return False
        return True

    def in_foreign_pour(self, x, y, net, m=0.85):
        for n, poly, *_ in HC + TOPPOUR:
            if n != net and any(inside(poly, x + dx, y + dy) for dx in (-m, 0, m) for dy in (-m, 0, m)):
                return True
        return not (1.0 < x < BW - 1.0 and 1.0 < y < BH - 1.0) or (x < 6.9 and 44.6 < y < 78.6)

    def fanout(self):
        """Give every GND and +3V3 SMD pad its own via(s) straight to the plane, as close as it will go."""
        obs = self.obstacles()
        many = {("C4", "GND"): 3, ("C5", "GND"): 3, ("C7", "GND"): 3, ("C8", "GND"): 3, ("C13", "GND"): 2, ("U4", "GND"): 2, ("D3", "GND"): 4,
                ("C18", "GND"): 4, ("C7", "+3V3"): 2, ("C8", "+3V3"): 3, ("C13", "+3V3"): 2, ("U6", "GND"): 1, ("L1", "+3V3"): 2}
        skip = {("Q1", "GND"), ("U1", "GND", "41"), ("U2", "GND", "7"), ("U2", "GND", "2"), ("U2", "+3V3"), ("U7", "GND"), ("D7", "GND"), ("R28", "+3V3")}
        fail = []
        for fp in self.b.GetFootprints():
            for pd in fp.Pads():
                net, ref, num = pd.GetNetname()[1:], fp.GetReference(), pd.GetNumber()
                if net not in ("GND", "+3V3") or pd.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or not num or (ref, net) in skip or (ref, net, num) in skip:
                    continue
                bb = pd.GetBoundingBox()
                x0, y0, x1, y1 = ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY
                cx, cy, done = (x0 + x1) / 2, (y0 + y1) / 2, 0
                w = min(0.5, x1 - x0, y1 - y0)
                cand = []
                for i in range(-30, 31):
                    for k in range(-30, 31):
                        x, y = cx + i * 0.1, cy + k * 0.1
                        d = math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))
                        if 0.38 < d < 2.4:
                            cand.append((d + 0.15 * math.dist((x, y), (cx, cy)), x, y))
                for _, x, y in sorted(cand):
                    if done >= many.get((ref, net), 1):
                        break
                    if self.in_foreign_pour(x, y, net) or not self.free(obs, x, y, 0.35, net):
                        continue
                    sx, sy = min(max(x, x0 + w / 2), x1 - w / 2), min(max(y, y0 + w / 2), y1 - w / 2)
                    n = max(1, int(math.dist((sx, sy), (x, y)) / 0.1))
                    if not all(self.free([o for o in obs if o[4] != net], sx + (x - sx) * i / n, sy + (y - sy) * i / n, w / 2, net) for i in range(n + 1)):
                        continue
                    self.track(net, [(sx, sy), (x, y)], w); self.via(net, x, y)
                    obs.append((x - 0.35, y - 0.35, x + 0.35, y + 0.35, net, "hole"))
                    for i in range(n + 1):
                        q = (sx + (x - sx) * i / n, sy + (y - sy) * i / n)
                        obs.append((q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2, net, "track"))
                    done += 1
                if not done:
                    fail.append((ref, num, net))
        print("plane vias missing for:", fail or "none")

    def stitch_hc(self, pitch=1.7, margin=0.75):
        """Via-stitch the three copies of every high-current pour; 0.8 mm vias with a 0.4 mm hole."""
        obs, count = self.obstacles(), {}
        for n, poly, *ly in HC:
            if ly and ly[0] != "FB":                     # single-layer pieces have nothing to join
                continue
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            y = min(ys) + margin
            while y <= max(ys) - margin:
                x = min(xs) + margin
                while x <= max(xs) - margin:
                    if all(inside(poly, x + dx, y + dy) for dx in (-margin, margin) for dy in (-margin, margin)) and self.free(obs, x, y, 0.4, n, 0.3):
                        self.via(n, x, y, 0.8, 0.4)
                        count[n] = count.get(n, 0) + 1
                    x += pitch
                y += pitch
        x = 16.1                                     # GND between the MOSFET source leads and the BATT- lug
        for y in (8.2, 9.9, 16.4, 18.1):
            for dx in (0, 1.7, 3.4, 5.1):
                if self.free(obs, x + dx, y, 0.4, "GND", 0.3):
                    self.via("GND", x + dx, y, 0.8, 0.4); count["GND"] = count.get("GND", 0) + 1
        print("high-current stitching vias:", count)

    def route_keepouts(self):
        for n, poly, *ly in HC:
            self.keepout([L for L in "FB" if not ly or L in ly[0]], poly, "ROUTE_ONLY")
        for n, poly in TOPPOUR:
            self.keepout("F", poly, "ROUTE_ONLY")
        for L, x0, y0, x1, y1 in ROUTE_KEEPOUT:
            self.keepout(L, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], "ROUTE_ONLY")


def inside(poly, x, y):
    c, n = False, len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def build():
    bd = Board()
    bd.pours()
    bd.critical()
    bd.fanout()
    bd.stitch_hc()
    return bd


if __name__ == "__main__":
    bd = build()
    bd.gnd()
    pcbnew.ZONE_FILLER(bd.b).Fill(bd.b.Zones())
    pcbnew.SaveBoard(bd.path, bd.b)
    print("placed", len(D.BOARD_PARTS), "footprints,", len(bd.nets), "nets")
