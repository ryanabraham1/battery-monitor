# Requirements

What the node has to do, in numbers. The board, firmware and checks are measured against this page.
The same PCB (rev C) is built two ways: **120 A** and **12 A** pulse. They differ in the shunt R1, the
battery fuse, the load resistor and `BUILD_A` in `firmware/include/config.h`.

## Measurement

| Quantity | 120 A build | 12 A build | Set by |
|---|---|---|---|
| Battery voltage range | 0–20 V working, survives 20 V continuous | same | D3 standoff, buck 32 V input |
| Voltage resolution | 1.25 mV per sample | same | INA226 bus register |
| Current range | ±163 A | ±81 A | INA226 ±81.92 mV across R1 |
| Current resolution | 5 mA per sample | 2.5 mA per sample | 2.5 µV / R1 |
| Samples in one pulse | about 6 pairs, 40–100 ms into the pulse | same | 8.8 ms per V+I pair |
| Internal-resistance range | 2–60 mΩ | 2–60 mΩ | – |
| Resistance resolution, one sample | 0.011 mΩ (1.25 mV / 110 A) | 0.10 mΩ (1.25 mV / 12.3 A) | – |
| Resistance accuracy, as built | ±1.6 % of reading ± lead setting | ±1.6 % ± 0.1 mΩ ± lead setting | shunt 1 %, 100 ppm/°C, INA226 0.1 % × 2 |
| Resistance accuracy, after one calibration | ±0.5 mΩ up to 40 mΩ | same | see `design.md` §5 |

Resistance is a difference of two readings (loaded minus open), so fixed offsets in voltage and
current cancel. The voltage is sensed after the battery
fuse, so nothing live on the board is unfused. The fuse is therefore inside the reading: about 1.3 mΩ for the 40 A part and
2.1 mΩ for the 30 A part, cold. It is subtracted together with the wires and contacts by the `lead` setting. The fuse
element warms during a pulse, more so at 120 A, so its value is best found by calibrating against a known battery, and
again after fitting a new fuse. The accuracy figures above assume that has been done.

## Current and time

| Path | Requirement | Design margin |
|---|---|---|
| Pulse: BATT+ → fuse → shunt → LOAD+ → load → LOAD− → MOSFET → BATT− | 120 A for 100 ms, at most every 30 s (12 A, every 10 s) | copper warms about 7–12 °C per pulse, see below |
| Pulse if firmware hangs | ends in hardware at about 220 ms (180–300 ms) | one-shot U5 |
| Charger path, both directions of the loop | 10 A maximum, 7.5 A continuous recommended | F1 (10 A) is the limit, not the copper: 0.16 W in the whole loop at 10 A |
| Shorted MOSFET, 120 A build | battery fuse must open | 40 A MIDI, below |

**Battery fuse.** Chosen from the [Littelfuse 498 (MIDI) opening-time table](https://assets.rs-online.com/v1698936350/Datasheets/c8a51198efa4b4342490f17758b40ad0.pdf).

| | 120 A build: **40 A** | 12 A build: **30 A** |
|---|---|---|
| Continuous load | 10 A = 25 % | 10 A = 33 % |
| Pulse | 120 A = 300 %. Minimum opening time 0.5 s, so a 0.1 s pulse uses at most a fifth of it, and the 0.3 s worst-case hardware timeout is still inside | 12 A = 41 %. No stress |
| MOSFET stuck on | about 106 A = 265 %. The table gives 5–100 s at 200 % and 0.5–3 s at 300 % (one revision says 15 s), so most likely under 30 s, but all the table guarantees is under 100 s. See below | 12 A never opens any fuse that can carry the charger. A thermal cut-off in series with the load resistor is needed instead (`setup.md` §1, `design.md` §4.5) |

**Stuck MOSFET, 120 A build.** Until the fuse opens, the load bank takes over 1 kW and the shunt and copper heat up
towards their limits (next section). Nothing electronic can stop it: the node only disconnects the charger and flashes red.
Mount the load bank on metal away from anything that burns, and unplug the battery at once. With three 0.25 Ω resistors
the fault current is about 123 A (over 300 %), so the fuse opens within 15 s by the table.
After such a fault, inspect the board and replace R1 and Q1.

**Dead short after the fuse.** The fuse can interrupt 1000 A at 32 V. A 12 mΩ battery through 4 mΩ of leads gives about
800 A, which is inside that; a very fresh battery on very short, thick leads gets close to it. Do not shorten the battery
pigtail below about 20 cm.

The old board's fuse holder was rated 30 A and carried a 15 A blade fuse. That holder is gone.

## Temperature

| Item | Requirement | Basis |
|---|---|---|
| Ambient | 0–45 °C, indoors | pit use |
| Inside the closed case | up to about 15 °C above ambient at 10 A charge (estimate: about 2 W in the case) | so 60 °C is used for part ratings |
| Shunt R1 | 9 W (0.5 mΩ) / 8 W (1 mΩ) at up to 70 °C terminal temperature, falling to 40 % at 130 °C (3.6 W for the 0.5 mΩ part) | [Bourns CSS2H-3920](https://www.bourns.com/docs/product-datasheets/css2h-3920.pdf) |
| Shunt load | 7.2 W for 0.1 s, 24 mW averaged; 0.05 W at 10 A charge | 60 °C needs no derating; over 8 W is unused |
| Shunt with a stuck MOSFET | 5.6 W until the fuse opens | allowed only up to about 108 °C at its terminals. Starting from 60 °C and with no cooling, that is reached in about 6 s, so it relies on the fuse and may be damaged if the fuse is slow |
| Firmware limits | no pulse with the MOSFET above 80 °C; no pulse and charger disconnected with any of the shunt, battery stud or charger fuse/relay above 85 °C, until all are below 65 °C. A sensor that is open blocks pulses and never releases a charger already held off; a shorted one counts as hot | four NTCs: TH1–TH4 |

## Copper

`tools/check_power.py` solves the current flow in the real filled pours and vias of the finished board.

| | Result |
|---|---|
| Board copper in the pulse loop | 0.39 mΩ, 5.7 W during a 120 A pulse |
| Hottest copper, per 100 ms pulse | 6.9 °C rise (a separate hand estimate gave 12 °C) |
| Hottest via barrel, per pulse | 3.9 °C rise |
| MOSFET stuck on at 120 A, no cooling at all | 40 °C after 5 s, 121 °C after 15 s |
| Charger loop at 10 A (including the ground return) | 1.6 mΩ, 0.16 W |

## Signals and stack-up

4 layers, 1.6 mm FR-4, 100 × 90 mm.

| Layer | Copper | Use |
|---|---|---|
| 1 top | 2 oz | all parts, USB, CAN, shunt sense, high-current pours |
| – | 0.20 mm prepreg (7628, Er about 4.4) | |
| 2 | 1 oz | ground, unbroken: no tracks at all |
| – | about 1.0 mm core | |
| 3 | 1 oz | 3.3 V plane under the logic, high-current pours and ground under the power parts, and three slow lines that pass the fuse slot |
| – | 0.20 mm prepreg | |
| 4 bottom | 2 oz | slow signals, ground, high-current pours |

| Pair | Target | Geometry | Calculated (`tools/impedance.py`) |
|---|---|---|---|
| USB D+/D− | 90 Ω ±10 % | layer 1, 0.38 mm tracks through the ESD part, 0.25/0.20 mm at the connector | 87–89 Ω |
| CAN H/L | 120 Ω ±10 % | layer 1, 0.20 mm tracks, 0.50 mm gap | 112 Ω |

If the fab's prepreg is not close to 0.20 mm, ask them to adjust these widths to hit the targets.
The board has one internal routed slot, 17.2 × 13.2 mm with 1 mm corner radius, for the body of the battery fuse. It is on the
board-outline layer.

CAN has an ESD part at each jack, then a common-mode choke, then the transceiver. Termination is split: 60.4 Ω + 60.4 Ω
with 4.7 nF from the middle to ground, switched in by two jumper caps on JP1.

Minimum track and gap 0.2 mm; signal via 0.7 mm pad / 0.3 mm hole; power via 0.8 / 0.4 mm.
