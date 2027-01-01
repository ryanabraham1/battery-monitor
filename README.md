# FRC Battery IR Monitor Node — 12 A build (PCB rev C)

An inline node that sits between a charger and a 12 V FRC battery (charger → node → battery).
It measures internal resistance with a 12 A / 100 ms pulse
load, and reports to a pit hub over wired CAN. No Wi-Fi or Bluetooth is used.

![3D render of the board with lugs, fuse, plugs and wires fitted](renders/3d_assembled.png)

**Status:** schematic and layout are complete (ERC and DRC clean) and ready to order. Node
firmware, the Raspberry Pi hub software and printable cases are included. Nothing has been built
or tested on real hardware yet: the firmware compiles and the hub passes a simulated-node test.

- **[docs/BOM.md](docs/BOM.md): everything to buy, with purchase links.**
- **[docs/setup.md](docs/setup.md): full shopping list (including the Pi and CAN HAT), assembly,
  flashing, hub install, CAN wiring.** Start here.
- [docs/requirements.md](docs/requirements.md): ranges, resolution, currents, fuse, temperatures, stack-up and impedance.
- [docs/review_response.md](docs/review_response.md): both outside design reviews, comment by comment, and what rev C changed.
- The **120 A build** of this same PCB is on the [`rev-b-120a-pcbway`](../../tree/rev-b-120a-pcbway) branch.
- [docs/design.md](docs/design.md): calculations, parts that differ from the original brief, open questions.

## Board at a glance

- 100 × 90 mm, 4 layers (2 oz outside, 1 oz inside), unbroken ground plane, four #10 mounting holes (0.196 in)
- ESP32-S3 (radio unused), INA226 current/voltage monitor with a 1 mΩ Kelvin-sensed shunt
- Charger relay on its normally-closed contact, so an unpowered node leaves the charger connected, with its own 10 A fuse
- Pulse-load MOSFET with a hardware one-shot that cuts the load after ~220 ms even if firmware hangs
- Two RJ45 jacks for daisy-chained CAN, each with ESD protection, a common-mode choke and split termination; USB-C for flashing and serial, JST-XH socket for an optional PN532 NFC reader
- Bolt-down lug pads for BATT±, CHG±, LOAD± (off-board 1 Ω 100 W resistor) and two M5 studs that carry a 30 A MIDI fuse, whose body sits in a slot in the board
- Four temperature sensors (MOSFET, shunt, battery stud, charger path); the charger is disconnected if one gets hot
- The same PCB makes the 120 A build: different R1, fuse, load resistor and `BUILD_A`
- Nodes of both builds can share one CAN bus and one hub

| Top copper | Bottom copper |
|---|---|
| ![Top copper layer](renders/top.png) | ![Bottom copper layer](renders/bottom.png) |

| Layer 2: ground | Layer 3: 3.3 V and high current |
|---|---|
| ![Ground plane](renders/in1.png) | ![Layer 3](renders/in2.png) |

| Bare board, top (3D) | Underside (3D) |
|---|---|
| ![Bare board](renders/3d_top.png) | ![3D render of the bottom](renders/3d_bottom.png) |

Full schematic: [hw/ir_node_schematic.pdf](hw/ir_node_schematic.pdf).

## Repository layout

| Folder | Contents |
|---|---|
| `docs/design.md` | Phase 1 design document: deviations, part choices, calculations, accuracy budget, open questions |
| `hw/` | KiCad 9 project: `ir_node.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, schematic PDF, ERC and DRC reports |
| `fab/` | `ir_node_gerbers.zip` (Gerbers + drill), `pcbway/` (PCBWay BOM and placement file), `ir_node_BOM_full.csv`, JLCPCB BOM and CPL |
| `renders/` | PNG previews of each copper layer and 3D views |
| `firmware/` | ESP32-S3 node firmware (PlatformIO, Arduino framework) |
| `hub/` | Raspberry Pi hub: CAN logger, SQLite history, web page, installer, simulated node and test |
| `case/` | Printable STLs: node base and lid, Pi tray, optional NFC reader holder |
| `tools/` | The Python scripts that generate everything (run with KiCad's bundled Python) |

## Ordering (PCBWay)

1. PCB: upload `fab/ir_node_gerbers.zip`. Options: **4 layers**, 100 × 90 mm, 1.6 mm FR-4,
   **2 oz outer and 1 oz inner copper**, ENIG (flat pads for the MOSFET and shunt). Layer order: F_Cu, In1_Cu, In2_Cu, B_Cu.
   Ask for impedance control: USB 90 Ω and CAN 120 Ω on the top layer, widths in
   [docs/requirements.md](docs/requirements.md#signals-and-stack-up). Minimum track/space on the board is 0.20/0.20 mm
   and the smallest via is 0.3 mm drill in a 0.7 mm pad. There is one internal slot (17.2 × 13.2 mm, for the fuse body) on the
   outline layer: check that the order preview shows it cut out.
2. Assembly: turnkey, top side only, 83 SMD placements of 48 part types. Upload
   `fab/pcbway/ir_node_BOM_PCBWay.csv` and `fab/pcbway/ir_node_CPL_PCBWay.csv`.
   To have PCBWay also fit the through-hole parts (relay, RJ45 ×2, JST-XH ×2, headers),
   upload `ir_node_BOM_PCBWay_with_THT.csv` instead and say so in the order notes.
3. The BOM lists a manufacturer part number for every line, the LCSC number as a sourcing
   reference, and which lines may be substituted. PCBWay emails about anything it wants to swap:
   passives, diodes and LEDs are free to swap like for like; the ICs, shunt R1, inductor L1, USB-C
   socket and buttons are not.
4. The placement file uses KiCad's own rotations and coordinates (no fab-specific offsets). Pin 1
   and polarity are marked on the silkscreen; `fab/layers_pdf/ir_node-F_Fab.pdf` is the assembly drawing.
5. If you did not order through-hole assembly, hand-solder the "THT" rows of
   `ir_node_BOM_PCBWay_with_THT.csv`.

## Ordering (JLCPCB)

**The quotes saved in the JLCPCB cart in November 2026 are for the old 2-layer board. Do not order them.**
The steps below build a new one.

### If someone else is paying (school purchasing)

JLCPCB has no public share link for a quote, so the purchaser rebuilds it in their own account.
It takes about five minutes per board:

1. Give them the three files for each board: `fab/ir_node_gerbers.zip`, `fab/ir_node_BOM_JLC.csv`
   and `fab/ir_node_CPL_JLC.csv` (the 120 A files are on the `rev-b-120a-pcbway` branch).
2. On [jlcpcb.com/quote](https://cart.jlcpcb.com/quote), upload the Gerber zip. Set **4 layers**, PCB Qty 10,
   Outer Copper Weight **2 oz**, Inner **1 oz**, surface finish ENIG, and impedance control on. Leave everything else at its default.
3. Turn on PCB Assembly: Standard, top side, PCBA Qty 10. Click Next, then upload the BOM and CPL
   and click Process.
4. Tick SW1 and SW2 (JLC unticks them because they share a part number). Click Next through the
   placement preview. Check Q1 (MOSFET), FL1 (choke), R1 and F1 there: they are new packages with no measured rotation offset yet.
5. Product description: Sensor/Controller/Precision Instrument → Current Sensor. Then Save to Cart.

If the school pays by purchase order and not by card, ask JLCPCB support which payment and
invoice options they accept for schools before building the cart.

**Rotation corrections.** JLC's models for these packages sit at a different zero rotation from
KiCad's footprints. `tools/gen_fab.py` now adds these offsets when it writes the CPL (`JLC_ROT`),
so a fresh upload places them correctly. Check in JLC's preview that each pink pin-1 dot sits on
the footprint's pin-1 triangle.

| Part | Package | Offset added to CPL rotation |
|---|---|---|
| U2 | VSSOP-10 | −90° (90° clockwise) |
| U3 | SOIC-8 | −90° |
| U4 | TSOT-23-6 | −90° |
| U7 | SOT-23-6 | −90° |
| U5 | SSOP-8 | 180° |
| U6 | SOT-23-5 | 180° |
| Q2 | SOT-23 | 180° |
| D7, D11 | SOT-23 | 180° |

Diodes, LEDs, C18, U1 (ESP32) and J8 (USB-C) were checked on the earlier boards and were correct as placed.
**Q1 (TO-263-7) and the CAN choke FL1 are new packages and have not been checked.**

## What else you need

The PCB is one part of the system. The complete list with quantities, notes and rough prices is
in [docs/setup.md](docs/setup.md#1-everything-to-buy). In short:

- **Per node:** 1 Ω 100 W resistor, normally-closed thermostat, 15 A series thermal cut-off, 30 A MIDI fuse, two SB50 connectors, 10 and 14 AWG wire, ring terminals, M4 and M5 hardware,
  an Ethernet patch cable, four #10-32 × 5/8 in screws, printed case
- **Hub (one per pit):** Raspberry Pi (3B+, 4 or 5), MCP2515 CAN HAT, microSD card, Pi power
  supply, one patch cable cut in half, printed tray

## Cases

![Printable case parts](case/preview.png)

## Regenerating

```
python tools/gen_footprints.py            # custom footprints
python tools/gen_sch.py                   # schematic from tools/design.py (then export the netlist to hw/ir_node.net)
python tools/gen_models.py                # 3D models, lugs, bolts, wires (pip install cadquery)
python tools/route.py <freerouting.jar>   # hand-laid copper, autoroute, planes, stitching, silkscreen; rerun if it reports open nets
python tools/gen_fab.py bom cpl pcbway gerbers renders
python tools/gen_case.py                  # case STLs (pip install "manifold3d<4" cadquery numpy scipy pillow matplotlib)
python tools/check_power.py               # resistance, loss and heating of the high-current copper
python tools/check_fit.py                 # lugs, bolts and plugs: collisions and distance to other nets
python tools/impedance.py                 # USB and CAN impedance
python hub/test_hub.py      # hub against a simulated node (needs: pip install python-can)
```
