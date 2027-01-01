# Response to the "Battery Monitor review" PDF

Every comment in the review, in order, and what was done. The fixes are in PCB **rev C**, which replaces
both earlier layouts: the 12 A board and the 120 A board are now the same PCB with a different shunt,
fuse and load resistor. Numbers come from `tools/check_power.py`, `tools/check_fit.py` and
`tools/impedance.py`, run on the finished board. Nothing has been built yet.

| # | Comment | What changed |
|---|---|---|
| 1 | Define more requirements: current-sense and voltage resolution etc. | New page: [requirements.md](requirements.md) |
| 2 | More thermistors at the hot spots | Four instead of one: TH1 MOSFET, TH2 shunt, TH3 BATT+ stud and fuse, TH4 charger fuse and relay. Firmware blocks pulses and disconnects the charger when one is hot, blocks pulses if a sensor fails, and the hub shows both |
| 3 | ESP32 placement makes every trace long | ESP32 moved to the left edge with USB directly below it and CAN beside it, and its pins reassigned so signals leave on the side they are needed. USB is about 10 mm long in all, was about 50. A few slow signals are still long: the charger thermistor (95 mm), relay drive (82 mm) and NFC I2C (80 mm), because those parts sit at the other end of the board |
| 4 | No copper around or under the antenna; put it at the board edge | Antenna is flush with the board edge. No copper on any layer under it, 3 mm beside it, and the corner above it is cleared as well. Wi-Fi is still unused, but it will work if you want it |
| 5 | CAN: one layer, differential, about 120 Ω | Both lines on the top layer the whole way, 0.2 mm tracks 0.5 mm apart, 112 Ω calculated, unbroken ground below |
| 6 | USB: 90 Ω differential on one layer over unbroken ground; route sensitive nets first; keep I2C away from USB; consider 4 layers | Done, including 4 layers. USB, CAN, shunt sense, buck and gate drive are laid by hand coordinates first and locked; the autorouter only gets the slow signals. USB is 87–89 Ω. I2C leaves from the other side of the module |
| 7 | Vias look like they have no annular ring | They had one; solder mask covers it in the 3D view. Signal vias are 0.7 mm with a 0.3 mm hole (0.2 mm ring), power vias 0.8/0.4. DRC now rejects anything under 0.15 mm |
| 8 | Better Kelvin connection on the shunt | New 4-terminal-style layout from the Bourns datasheet: the sense pair starts at the middle of each pad's inner edge, runs together under the part and goes straight to the filter and INA226 |
| 9 | Fuse holder is 30 A, 15 A fuse would blow at 120 A | Agreed for the 120 A pulse. Holder removed. Bolt-down MIDI fuse: 40 A for the 120 A build, 30 A for the 12 A build. Reasoning in [requirements.md](requirements.md#current-and-time). The 120 A branch had a 60 A fuse, which would have been too slow to clear a shorted MOSFET |
| 10 | Right angle and stub on CAN to TP6/TP7 | TP6 and TP7 removed. The pair runs jack → transceiver → ESD part → terminator → jack with no right angles; the only taps are two of under 2 mm to the terminator |
| 11 | Thin copper carrying charge current on the ground return | Ground return is now a full plane plus ground pours on the other layers. CHG− to BATT− is 0.6 mΩ, 0.06 W at 10 A |
| 12 | 120 A path chopped up; few small vias; no top path | Battery, MOSFET, shunt and load lugs are now side by side, joined by pours on three layers with about 300 vias of 0.4 mm. 0.41 mΩ in total, about 8–12 °C rise per pulse |
| 13 | C13/C14 far from the ESP32 3V3 pin | Both directly at the pin, 100 nF first, each with its own ground vias |
| 14 | 3V3 stitched together with thin tracks | 3.3 V is a plane on layer 3. Every 3.3 V pin has its own via to it |
| 15 | Shunt is 2 W: derate for the enclosure temperature | Now 9 W (0.5 mΩ) or 8 W (1 mΩ). At 60 °C in the case it needs no derating for pulses or charging. With a stuck MOSFET in the 120 A build it depends on the fuse opening in time. See [requirements.md](requirements.md#temperature) |
| 16 | BUCK_SW should be a pour | It is, kept small and on the top layer only |
| 17 | Rotate the buck input caps so their ground meets the buck's ground | Done; layout follows Figure 25 of the [AP6320x datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf) |
| 18 | Rotate the inductor, shorten feedback | The feedback divider was moved next to the chip instead of turning the inductor, which has the same effect: the feedback track is 3.4 mm (was 8) and on the opposite side from the switch node. The inductor sits right at the switch pin |
| 19 | One-shot timing capacitor has a big, badly grounded loop | C10 and R14 are 3 mm from U5. While checking this I found a **schematic error**: C10 and pin 6 were both tied to ground, but the [TI datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf) says pin 6 (Cext) connects only to the capacitor. Fixed: C10 now sits between pins 6 and 7 |
| 20 | Probably more ground-return problems; 4 layers is easier | 4 layers, layer 2 is ground with no tracks in it, and about 250 ground stitching vias |
| 21 | Ring terminals: VBAT could short to ground vias; add lugs, bolts and wires to the CAD | Lugs, bolts, nuts, fuse, plugs and wire stubs are in the 3D model. The pour under each live lug extends to the board edge, so there is no ground copper or via to hit. With a lug turned 15° either way the closest foreign copper is 1.3 mm (LOAD−); BATT+ is 2.1 mm. Use heat-shrink on the barrels |
| 22 | MOSFET, both halves of connectors, USB-C, J9, J10 missing in CAD; try SMD IRL40SC228 | All modelled. IRL40SC228 fitted (0.65 mΩ max, in stock); the old IRLB3034 was also end-of-life. No part of the board is without a model now |
| 23 | Are the buttons only for flashing? | Yes. BOOT and RESET are only needed if USB flashing ever fails. They stay, reachable with a paperclip through two holes in the lid |
| 24 | Relay has no 3D model; does it fit the enclosure? | Modelled at 15.7 mm tall. Lid clearance above the board is 21 mm; the tallest item is the fuse bolt. The case script checks every model against the case |
| 25 | Silkscreen overlaps and sits on pads | References are now placed automatically where they touch nothing; DRC treats silkscreen faults as errors. About eight references with no room are only on the assembly drawing |
| 26 | BOOT pin needs a pull-up and capacitor | R30 10 kΩ and C19 100 nF added |
| 27 | Pointless track between the two unused relay pins | Removed; the unused contact is unconnected and ground is kept away from it |

## What this costs

- The board grew from 100 × 80 to **100 × 90 mm**, from 2 to **4 layers**, so the bare board is dearer. It is
  still inside the 100 × 100 mm size that fabs price lowest.
- **ESP32 pins moved.** Old firmware will not run on this board and the new firmware will not run on an old one.
- **The case changed.** Reprint base and lid.
- Any saved quote for an earlier version is out of date.

## Still to be checked on a real board

1. One-shot timeout, before connecting a battery: power from USB, hold RESET so the ESP32 lets go of its pins, touch the LOAD_EN end of R15 to 3.3 V,
   and confirm on a scope that the PULSE test point goes high and drops by itself after 180–300 ms.
2. On the first pulse: gate waveform at the GATE test point, drain voltage, and the voltage on C18 at turn-off. C18 must stay under 32 V, the limit of the buck converter.
3. Temperature of the MOSFET, shunt and fuse bolts after ten pulses 30 s apart.
4. The fuse choice rests on Littelfuse's table. Another brand's MIDI fuse can differ.
5. MOSFET, shunt and fuse rotation in the assembler's placement preview; these packages are new to this board.
