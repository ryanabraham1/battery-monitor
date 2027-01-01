"""Build the board: hand-laid critical copper (gen_pcb.py), autoroute the slow signals, pour, stitch, silkscreen, save.

    python tools/route.py <freerouting-1.9.0.jar> [passes]      (run with KiCad's bundled Python)
"""
import os, sys, subprocess, math, re
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
import gen_pcb
from gen_pcb import OX, OY, BW, BH, F, B_, I1, I2, pt
import silk

jar = sys.argv[1]
passes = sys.argv[2] if len(sys.argv) > 2 else "40"
HW = gen_pcb.HW
RDIR = os.path.join(HW, "route")
os.makedirs(RDIR, exist_ok=True)
dsn, ses, tmp = (os.path.join(RDIR, "ir_node." + e) for e in ("dsn", "ses", "kicad_pcb"))

bd = gen_pcb.build()
bd.route_keepouts()
pcbnew.SaveBoard(tmp, bd.b)
b = pcbnew.LoadBoard(tmp)
# tell the router that GND and the plane copper of +3V3 already exist: every pad has its own via to the plane


def key(t):
    e = sorted(((round(ToMM(p.x), 2), round(ToMM(p.y), 2)) for p in (t.GetStart(), t.GetEnd())))
    return t.GetNetname(), t.Type(), tuple(e)


PLANES = ("/GND", "/+3V3")
mine = {key(t) for t in b.GetTracks()}
assert pcbnew.ExportSpecctraDSN(b, dsn), "DSN export failed"
text = open(dsn, encoding="utf8").read()
for n in ("GND", "+3V3"):       # keep only through-hole/SMD pins out of the ratsnest for the plane nets
    text = re.sub(r'\(net "?/%s"?\s*\(pins[^)]*\)\s*\)' % re.escape(n), '(net "/%s")' % n if n != "GND" else "(net /GND)", text)
open(dsn, "w", encoding="utf8").write(text)
if os.path.exists(ses):
    os.remove(ses)
r = subprocess.run(["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", passes, "-mt", "1"], capture_output=True, text=True, timeout=1500, cwd=RDIR)
print("\n".join(l for l in r.stdout.splitlines() if "WARN" in l or "ERROR" in l or "complet" in l.lower())[-1500:])
assert os.path.exists(ses), "no session file produced:\n" + r.stdout[-1500:] + r.stderr[-800:]
assert pcbnew.ImportSpecctraSES(b, ses), "SES import failed"

junk = [t for t in b.GetTracks() if t.GetNetname() in PLANES and key(t) not in mine]      # the planes do this job
for t in junk:
    b.Remove(t)
print("hand-laid copper changed by the router:", len(mine - {key(t) for t in b.GetTracks()}), "| plane-net tracks dropped:", len(junk))
b.BuildConnectivity()
for _ in range(5):                                       # crumbs the router leaves behind
    con = b.GetConnectivity()
    dead = [t for t in b.GetTracks() if key(t) not in mine and t.Type() != pcbnew.PCB_VIA_T and (t.GetLength() < FromMM(0.02) or con.TestTrackEndpointDangling(t, False))]
    for t in dead:
        b.Remove(t)
    b.BuildConnectivity()
    if not dead:
        break
for z in list(b.Zones()):
    if z.GetZoneName() == "ROUTE_ONLY":
        b.Remove(z)
bd.b = b
bd.nets = {n.GetNetname().lstrip("/") if n.GetNetname().startswith("/") else n.GetNetname(): n for n in b.GetNetInfo().NetsByName().values()}
pcbnew.SaveBoard(bd.path, b)          # saved next to its project file, so the reload picks up the design rules
b = bd.b = pcbnew.LoadBoard(bd.path)
bd.nets = {n.GetNetname()[1:] if n.GetNetname().startswith("/") else n.GetNetname(): n for n in b.GetNetInfo().NetsByName().values()}
bd.gnd()
fill = lambda: pcbnew.ZONE_FILLER(b).Fill(b.Zones())
fill()

# GND stitching: a regular grid wherever all GND layers are present, denser along CAN and USB
obs = bd.obstacles()
gz = [z for z in b.Zones() if z.GetNetname() == "/GND" and not z.GetIsRuleArea()]


def on(x, y, L):
    return any(z.IsOnLayer(L) and z.HitTestFilledArea(L, pt(x, y), 0) for z in gz)


n = 0
for step, box in ((3.5, (1.5, 1.5, BW - 1.5, BH - 1.5)),):
    y = box[1]
    while y <= box[3]:
        x = box[0]
        while x <= box[2]:
            if not bd.in_foreign_pour(x, y, "GND", 0.8) and bd.free(obs, x, y, 0.35, "GND", 0.25) and any(on(x, y, L) for L in (F, B_)):
                bd.via("GND", x, y)
                n += 1
            x += step
        y += step
print("GND stitching vias:", n)
silk.place(bd)
fill()
b.BuildConnectivity()
left = b.GetConnectivity().GetUnconnectedCount(False)
pcbnew.SaveBoard(bd.path, b)
print("tracks + vias:", len(b.GetTracks()))
print("unconnected:", left)
sys.exit(3 if left else 0)          # Freerouting is not repeatable: if a net is left open, run this again
