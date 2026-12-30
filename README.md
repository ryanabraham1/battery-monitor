# FRC Battery IR Monitor Node — hardware rev B (120 A pulse)

An inline node that sits between a charger and a 12 V FRC battery (charger → node → battery).
It measures internal resistance with a ~110 A / 100 ms pulse
load, and reports to a pit hub over wired CAN. No Wi-Fi or Bluetooth is used.

![3D render of the top of the board](renders/3d_top.png)

**Status:** schematic and layout are complete (ERC and DRC clean) and ready to order. Node
firmware, the Raspberry Pi hub software and printable cases are included. Nothing has been built
or tested on real hardware yet: the firmware compiles and the hub passes a simulated-node test.

- **[docs/BOM.md](docs/BOM.md): everything to buy, with purchase links.**
- **[docs/setup.md](docs/setup.md): full shopping list (including the Pi and CAN HAT), assembly,
  flashing, hub install, CAN wiring.** Start here.
- [docs/rev_b_120A.md](docs/rev_b_120A.md): what rev B changes from rev A (the `main` branch), its
  calculations, and what to check before the first pulse.
- [docs/design.md](docs/design.md): rev A calculations, parts that differ from the original brief, open questions.

## Board at a glance

- 100 × 80 mm, 2 layers, 2 oz copper, four #10 mounting holes (0.196 in)
- ESP32-S3 (radio unused), INA226 current/voltage monitor with a 0.5 mΩ Kelvin-sensed shunt
- Charger relay on its normally-closed contact, so an unpowered node leaves the charger connected, with its own 10 A fuse
- Two pulse-load MOSFETs in series, so one shorted MOSFET cannot leave the load on; firmware tests both before every
  pulse, and a hardware one-shot cuts the load after ~220 ms even if firmware hangs
- Two RJ45 jacks for daisy-chained CAN, USB-C for flashing and serial, JST-XH socket for an optional PN532 NFC reader
- Bolt-down lug pads for BATT±, CHG±, LOAD± (off-board 0.1 Ω load bank) and two M5 studs that carry a 50 A MIDI fuse

| Top copper | Bottom copper |
|---|---|
| ![Top copper layer](renders/top.png) | ![Bottom copper layer](renders/bottom.png) |

| Component placement | Underside (3D) |
|---|---|
| ![Component placement](renders/place.png) | ![3D render of the bottom](renders/3d_bottom.png) |

Full schematic: [hw/ir_node_schematic.pdf](hw/ir_node_schematic.pdf).

## Repository layout

| Folder | Contents |
|---|---|
| `docs/design.md` | Phase 1 design document: deviations, part choices, calculations, accuracy budget, open questions |
| `hw/` | KiCad 9 project: `ir_node.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, schematic PDF, ERC and DRC reports |
| `fab/` | `ir_node_gerbers.zip` (Gerbers + drill), `ir_node_BOM_JLC.csv`, `ir_node_CPL_JLC.csv`, `ir_node_BOM_full.csv` |
| `renders/` | PNG previews of each copper layer and 3D views |
| `firmware/` | ESP32-S3 node firmware (PlatformIO, Arduino framework) |
| `hub/` | Raspberry Pi hub: CAN logger, SQLite history, web page, installer, simulated node and test |
| `case/` | Printable STLs: node base and lid, Pi tray, optional NFC reader holder |
| `tools/` | The Python scripts that generate everything (run with KiCad's bundled Python) |

## Ordering (JLCPCB)

1. Upload `fab/ir_node_gerbers.zip`. Options: 2 layers, 1.6 mm, **2 oz outer copper**, 100 × 80 mm.
2. Enable PCB assembly, top side. Upload `ir_node_BOM_JLC.csv` and `ir_node_CPL_JLC.csv`.
3. **Check every part's orientation in JLC's placement preview** before paying — rotation
   conventions differ between KiCad and JLC for some packages (SOT-23, diodes, the ESP32 module).
4. Hand-solder the through-hole parts listed as "hand-solder / THT" in `ir_node_BOM_full.csv`.

PCBWay or any other fab can use the same Gerber zip; give them `ir_node_BOM_full.csv`, which has
manufacturer part numbers as well as LCSC numbers.

## What else you need

The PCB is one part of the system. The complete list with quantities, notes and rough prices is
in [docs/setup.md](docs/setup.md#1-everything-to-buy). In short:

- **Per node:** two 0.2 Ω 100 W resistors, normally-closed thermostat, 50 A MIDI fuse (Littelfuse 0498050.M), two SB50 connectors, 6, 8 and 10 AWG wire, ring terminals, M4 and M5 hardware,
  an Ethernet patch cable, four #10-32 × 5/8 in screws, printed case
- **Hub (one per pit):** Raspberry Pi (3B+, 4 or 5), MCP2515 CAN HAT, microSD card, Pi power
  supply, one patch cable cut in half, printed tray

## Cases

![Printable case parts](case/preview.png)

## Regenerating

```
python tools/gen_sch.py     # schematic from tools/design.py
python tools/route.py <freerouting.jar> [passes]   # place, autoroute, pour (current board: Freerouting 1.9.0, 80 passes)
python tools/gen_fab.py     # BOM, CPL, Gerbers, renders
python tools/gen_case.py    # case STLs (needs: pip install "manifold3d<3.5" numpy pillow matplotlib)
python hub/test_hub.py      # hub against a simulated node (needs: pip install python-can)
```

The scripts run on Windows (KiCad's bundled Python) and on Linux (KiCad 9 from the
`ppa:kicad/kicad-9.0-releases` PPA, system `python3`, `kicad-cli` on PATH, stock libraries in
`/usr/share/kicad`). Set `KICAD_DIR`, `KICAD9_SYMBOL_DIR`, `KICAD9_FOOTPRINT_DIR` or `KICAD_CLI`
if KiCad lives somewhere else. Freerouting needs a display; on a headless machine run
`route.py` under `xvfb-run -a`. Between `gen_sch.py` and `route.py`, refresh the netlist and check ERC;
after routing, check DRC:

```
kicad-cli sch export netlist -o hw/ir_node.net hw/ir_node.kicad_sch
kicad-cli sch erc -o hw/erc.rpt hw/ir_node.kicad_sch
kicad-cli pcb drc --schematic-parity -o hw/drc.rpt hw/ir_node.kicad_pcb
```
