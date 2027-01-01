"""Turn the routed board into the build named by BUILD in design.py without routing it again.

    edit BUILD in tools/design.py (and BUILD_A in firmware/include/config.h), then
    python tools/gen_sch.py; export the netlist; python tools/set_build.py; python tools/gen_fab.py ...

The copper is identical in both builds. Only part values, part numbers and three silkscreen lines differ.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import design as D

PCB = os.path.join(os.path.dirname(__file__), "..", "hw", "ir_node.kicad_pcb")
t = open(PCB, encoding="utf8").read()
q = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
changed = []
parts = {p["ref"]: p for p in D.PARTS}
blocks = re.split(r"(?m)^(?=\t\(footprint )", t)
for i, b in enumerate(blocks[1:], 1):
    p = parts[re.search(r'\(property "Reference" "([^"]+)"', b).group(1)]
    n = b
    for key, val in (("Value", p["value"]), ("LCSC", p["lcsc"]), ("MPN", p["mpn"])):
        if val:
            n = re.sub(r'(\(property "%s" )"(?:[^"\\]|\\.)*"' % key, lambda m: m.group(1) + '"%s"' % q(val), n, count=1)
    if n != b:
        changed.append(p["ref"]); blocks[i] = n
t = "".join(blocks)
big = D.BUILD == "120A"
t = re.sub(r"F2 \d+A MIDI FUSE", "F2 %s MIDI FUSE" % ("40A" if big else "30A"), t)
t = re.sub(r"\d+ A build: R1 = [\d.]+ mOhm", "%s A build: R1 = %s mOhm" % (D.BUILD[:-1], "0.5" if big else "1"), t)
open(PCB, "w", encoding="utf8", newline="\n").write(t)
print("board set to the %s build; parts changed: %s" % (D.BUILD, changed or "none"))
