# Response to the design reviews

Two sets of comments: the ["Battery Monitor review" PDF](#the-battery-monitor-review-pdf) and the
["rev b" tab](#the-rev-b-tab) of the review document. Every comment is listed, in order, with what was done. The fixes are in PCB **rev C**, which replaces
both earlier layouts: the 12 A board and the 120 A board are now the same PCB with a different shunt,
fuse and load resistor. Numbers come from `tools/check_power.py`, `tools/check_fit.py` and
`tools/impedance.py`, run on the finished board. Nothing has been built yet.

## The "Battery Monitor review" PDF

| # | Comment | What changed |
|---|---|---|
| 1 | Define more requirements: current-sense and voltage resolution etc. | New page: [requirements.md](requirements.md) |
| 2 | More thermistors at the hot spots | Four instead of one: TH1 MOSFET, TH2 shunt, TH3 BATT+ stud and fuse, TH4 charger fuse and relay. Firmware blocks pulses and disconnects the charger when one is hot, blocks pulses if a sensor fails, and the hub shows both |
| 3 | ESP32 placement makes every trace long | ESP32 moved to the left edge with USB directly below it and CAN beside it, and its pins reassigned so signals leave on the side they are needed. USB is about 10 mm long in all, was about 50. A few slow signals are still long: the charger thermistor (111 mm), relay drive (116 mm) and NFC I2C (79–92 mm), because those parts sit at the other end of the board |
| 4 | No copper around or under the antenna; put it at the board edge | Antenna is flush with the board edge. No copper on any layer under it, 3 mm beside it, and the corner above it is cleared as well. Wi-Fi is still unused, but it will work if you want it |
| 5 | CAN: one layer, differential, about 120 Ω | Both lines on the top layer the whole way, 0.2 mm tracks 0.5 mm apart, 112 Ω calculated, unbroken ground below |
| 6 | USB: 90 Ω differential on one layer over unbroken ground; route sensitive nets first; keep I2C away from USB; consider 4 layers | Done, including 4 layers. USB, CAN, shunt sense, buck and gate drive are laid by hand coordinates first and locked; the autorouter only gets the slow signals. USB is 87–89 Ω. I2C leaves from the other side of the module |
| 7 | Vias look like they have no annular ring | They had one; solder mask covers it in the 3D view. Signal vias are 0.7 mm with a 0.3 mm hole (0.2 mm ring), power vias 0.8/0.4. DRC now rejects anything under 0.15 mm |
| 8 | Better Kelvin connection on the shunt | New 4-terminal-style layout from the Bourns datasheet: the sense pair starts at the middle of each pad's inner edge, runs together under the part and goes straight to the INA226 |
| 9 | Fuse holder is 30 A, 15 A fuse would blow at 120 A | Agreed for the 120 A pulse. Holder removed. Bolt-down MIDI fuse: 40 A for the 120 A build, 30 A for the 12 A build. Reasoning in [requirements.md](requirements.md#current-and-time). The 120 A branch had a 60 A fuse, which would have been too slow to clear a shorted MOSFET |
| 10 | Right angle and stub on CAN to TP6/TP7 | TP6 and TP7 removed. The pair runs jack → ESD part → choke → ESD part → jack with no right angles; the transceiver and terminator hang off the choke |
| 11 | Thin copper carrying charge current on the ground return | Ground return is now a full plane plus ground pours on the other layers. CHG− to BATT− is 0.8 mΩ, 0.08 W at 10 A |
| 12 | 120 A path chopped up; few small vias; no top path | Battery, MOSFET, shunt and load lugs are now side by side, joined by pours on three layers with about 300 vias of 0.4 mm. 0.39 mΩ in total, about 7–12 °C rise per pulse |
| 13 | C13/C14 far from the ESP32 3V3 pin | Both directly at the pin, 100 nF first, each with its own ground vias |
| 14 | 3V3 stitched together with thin tracks | 3.3 V is a plane on layer 3. Every 3.3 V pin has its own via to it |
| 15 | Shunt is 2 W: derate for the enclosure temperature | Now 9 W (0.5 mΩ) or 8 W (1 mΩ). At 60 °C in the case it needs no derating for pulses or charging. With a stuck MOSFET in the 120 A build it depends on the fuse opening in time. See [requirements.md](requirements.md#temperature) |
| 16 | BUCK_SW should be a pour | It is, kept small and on the top layer only |
| 17 | Rotate the buck input caps so their ground meets the buck's ground | Done; layout follows Figure 25 of the [AP6320x datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf) |
| 18 | Rotate the inductor, shorten feedback | The feedback divider was moved next to the chip instead of turning the inductor, which has the same effect: the feedback track is 4.8 mm in all, including the added capacitor C23 (was 8) and on the opposite side from the switch node. The inductor sits right at the switch pin |
| 19 | One-shot timing capacitor has a big, badly grounded loop | C10 and R14 are 3 mm from U5. While checking this I found a **schematic error**: C10 and pin 6 were both tied to ground, but the [TI datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf) says pin 6 (Cext) connects only to the capacitor. Fixed: C10 now sits between pins 6 and 7 |
| 20 | Probably more ground-return problems; 4 layers is easier | 4 layers, layer 2 is ground with no tracks in it, and about 300 ground vias |
| 21 | Ring terminals: VBAT could short to ground vias; add lugs, bolts and wires to the CAD | Lugs, bolts, nuts, fuse, plugs and wire stubs are in the 3D model. The pour under each live lug extends to the board edge, so there is no ground copper or via to hit. With a lug turned 15° either way the closest foreign copper is 1.1 mm (BATT+) and 1.3 mm (LOAD−). Use heat-shrink on the barrels |
| 22 | MOSFET, both halves of connectors, USB-C, J9, J10 missing in CAD; try SMD IRL40SC228 | All modelled. IRL40SC228 fitted (0.65 mΩ max, in stock); the old IRLB3034 was also end-of-life. No part of the board is without a model now |
| 23 | Are the buttons only for flashing? | Yes. BOOT and RESET are only needed if USB flashing ever fails. They stay, reachable with a paperclip through two holes in the lid |
| 24 | Relay has no 3D model; does it fit the enclosure? | Modelled at 15.7 mm tall. Lid clearance above the board is 21 mm; the relay is the tallest item. The case script checks every model against the case |
| 25 | Silkscreen overlaps and sits on pads | References are now placed automatically where they touch nothing; DRC treats silkscreen faults as errors. About eight references with no room are only on the assembly drawing |
| 26 | BOOT pin needs a pull-up and capacitor | R30 10 kΩ and C19 100 nF added |
| 27 | Pointless track between the two unused relay pins | Removed; the unused contact is unconnected and ground is kept away from it |

## The "rev b" tab

These comments were written on the earlier, 2-layer 120 A layout. Rev C had already replaced that layout, so many were
settled; the ones marked **new** led to changes in this round.

| # | Comment | Where it stands in rev C |
|---|---|---|
| 1 | USB pins bypass the TVS; broken ground and crosstalk; 90 Ω pair | D+ and D− run connector → U7 → ESP32, with no way round it. 87–89 Ω, 10 mm, top layer only, no NFC or I2C track near, unbroken ground below |
| 2 | I2C ground return is chopped | The whole of layer 2 is ground with no tracks in it, so the return follows the signal |
| 3 | No copper around the antenna; board edge | Done, see comment 4 above |
| 4 | Charging current path is poor | Pours on three layers. Whole loop 1.6 mΩ, 0.16 W at 10 A |
| 5 | MOSFET out of stock | Replaced by IRL40SC228, in stock |
| 6 | Fuse does not sit flush, needs a cutout; parts too near it; put it in CAD | **New.** The board has a slot for the fuse body, so the blades lie flat on the pads and the brass spacer nuts are gone. R6, TP1 and the gate-drive lines were moved clear. The fuse is in the 3D model and `check_fit.py` checks it: 0.6 mm round the body, touching nothing |
| 7 | Thicker 3V3, stitched poorly | 3.3 V is a plane on layer 3 |
| 8 | CAN reaches the chip before the TVS | **New.** Each jack has its own ESD part (D7, D11) as the first thing the cable meets |
| 9 | CAN not differential, 120 Ω | One layer all the way, 112 Ω coupled |
| 10 | R20 as close as possible to U3 | **New.** The two taps to the terminator leave from U3's pins and the choke. Without jumper caps about 5 mm of track per line is left hanging. The resistors are behind the jumpers, 9 mm from U3 |
| 11 | Remove the CAN test points | Removed |
| 12 | Add common-mode filtering: split termination, choke or both | **New.** Both, in the order of the reference photo: ESD part, choke (TDK ACT1210-510), split termination (60.4 Ω + 60.4 Ω, 4.7 nF to ground), transceiver. JP1 is now four pins with two jumper caps, so both halves disconnect on nodes in the middle of the chain |
| 13 | BUCK_SW gets very thin | A pour the whole way |
| 14 | Drop the RC filter on the current sense, or leave it unfitted | **New.** R4 and R5 are 0 Ω and C1 is not fitted. The pads stay |
| 15 | Move the feedback resistors onto the buck chip; rotate the inductor for a shorter feedback trace | The resistors are beside the chip's feedback pin and the whole feedback net is 4.8 mm. The inductor was **not** rotated: its output end is not where feedback is taken. The divider reads the 3.3 V plane through a via next to it, so turning the inductor would not shorten anything, and its switch end is already at the chip |
| 16 | More pours for 3.3 V | Plane, as 7 |
| 17 | Chopped decoupling capacitors (C2 and others) | Each now sits 2–4 mm from its pin, with its own via to the ground plane |
| 18 | Buck circuit does not match the datasheet | **New.** The table pictured, with 100 k / 22.1 k, is for a different regulator; ours is the AP63200. It did differ from its own table too, so it now matches that part for part: 196 k / 62 k, 100 pF, 6.8 µH, 2 × 22 µF |
| 19 | Tap the bus after the fuse, for safety | **New.** The voltage sense and its test point are behind the fuse. Only the BATT+ stud itself is unfused. The cost is that the fuse's own resistance (1.3 or 2.1 mΩ) is in the reading; the firmware subtracts it by default and it should be calibrated, see [setup.md](setup.md#4-flash-and-configure-a-node) |
| 20 | C18's can could be shorted to the LOAD+ lug | **New.** Moved and turned: 13.7 mm from the LOAD+ stud to the can, and the bare part of the lug reaches 11.0 mm. The lug points away from it |
| 21 | Q2 should be turned another 90° | **New.** Turned |
| 22 | Lugs, bolts and wires in CAD; stitching vias near the positive lugs | In the 3D model. Closest foreign copper to BATT+ is 1.1 mm and to CHG+ 3.5 mm, with the lug turned 15° either way. Ground vias keep out of that area |
| 23 | Board very thin at the mounting hole | **New.** All four holes moved in to 4.5 mm from each edge, which leaves 2.0 mm of board |
| 24 | LEDs must be visible in the case | There is a window in the lid above them |
| 25 | Silkscreen on copper | Labels are placed where they touch no pad or hole, and DRC checks it |
| 26 | Track between the unused relay pins | Removed |
| 27 | Pull-up and capacitor on BOOT | R30 and C19 |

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
