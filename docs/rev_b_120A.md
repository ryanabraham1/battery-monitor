# Rev B: 120 A pulse load

Rev B raises the test pulse from about 12 A to about 105–125 A (depending on the load bank), so
the battery is measured at a current close to what a robot actually draws. The logic, CAN
and USB sections are the same as rev A (`main` branch). Apart from the high-current path, the only
change is the 3.3 V buck (U4), because the original part went out of stock (see the table).

Nothing here has been built. The numbers below are calculations from datasheet-level figures I
could look up; the items in "Check before trusting it" are the ones I could not verify.

## What changed

| | Rev A (`main`) | Rev B (this branch) |
|---|---|---|
| Pulse current | ~12 A | ~104 A with 0.1 Ω, ~121 A with 0.083 Ω |
| Load (off-board) | 1 × 1 Ω 100 W | 2 × 0.2 Ω 100 W in parallel (or 3 × 0.25 Ω for the full 120 A) |
| Battery fuse | 15 A ATO blade in an on-board holder | 50 A bolt-down MIDI fuse (Littelfuse 0498050.M) across two M5 studs on the board |
| Charger fuse | shared with the battery fuse | its own 10 A SMD fuse (F1) |
| Shunt R1 | 1 mΩ | 0.5 mΩ 3 W (INA226 full scale 164 A), on the pads its datasheet specifies, sensed at the inner pad edges |
| Flyback diode D2 | SS54, SMA | SS56C, SMC (150 A surge rating) |
| Bulk capacitor | none | C18, 100 µF 35 V across VNODE |
| Gate resistor R12 | 10 Ω | 470 Ω (switches the current over ~10 µs) |
| Load switch | one MOSFET | two in series (Q1, Q3), each with its own driver and GPIO, tested before every pulse |
| MOSFET position | mid-board, return through the ground pour | next to the BATT− lug, 5 mm return path |
| BATT+ connection | M4 pad | M5 stud shared with the fuse |
| Battery / load wire | 10 AWG / 14 AWG | 6–8 AWG / 8 AWG |
| 3.3 V buck U4 | AP63203WU-7, fixed 3.3 V, 3.8–32 V in | TI LMR51430YFDDCR (C5219261), 4.5–36 V in, set to 3.33 V by R28/R29 (100 k / 22 k); same footprint. L1 becomes 2.2 µH (C36409) and a 100 nF bypass C19 is added at the VIN pin |

## How the current flows

```
BATT+ ring terminal ─┐
                     ├─ stud J1 ══ MIDI fuse 50 A ══ stud J14 ── R1 0.5 mΩ ── VNODE ── LOAD+ lug
BATT+ voltage sense ─┘                                                          │
                                                                    load bank 0.1 Ω (off-board)
                                                                                │
BATT− lug ── Q1 source   Q1 drain ── Q3 source   Q3 drain ──────────────── LOAD− lug
```

The battery's ring terminal sits directly on the fuse blade, so the 120 A never passes through
the J1 pad itself; the pad only feeds the voltage sense. The charger joins at VNODE through the
relay and F1, as before.

## Calculations

**Pulse current.** Loop resistance = load + battery + everything else. With a healthy 12 mΩ
battery, 0.5 mΩ shunt, ~1 mΩ fuse, ~4 mΩ for the two MOSFETs and ~4 mΩ of leads and contacts:

- 2 × 0.2 Ω (0.100 Ω): 12.7 V / 0.122 Ω ≈ **104 A**
- 3 × 0.25 Ω (0.083 Ω): 12.7 V / 0.105 Ω ≈ **121 A**

A weak 40 mΩ battery gives about 85 A and sags to roughly 9 V at its terminals. After the SS34
that leaves the buck about 8.5 V, well above its 4.5 V minimum, so the logic rides through.

**Pulse energy.** 110 A × 11 V × 0.1 s ≈ 120 J per test, almost all of it in the load bank. If
firmware hangs with the pin high, the hardware one-shot still ends the pulse at ~220 ms (≈ 270 J).

**Copper.** A 100 ms pulse is too short for the usual steady-state trace tables, so the limit is
adiabatic heating: ΔT = I²·ρ·t / (A²·c). The narrowest pour in the loop is 9 mm wide on both
layers of 2 oz copper (A = 1.26 mm²): ΔT ≈ 120² × 1.7e-8 × 0.1 / ((1.26e-6)² × 3.45e6) ≈ **4.5 °C
per pulse**. Firmware enforces 30 s between tests, so it never accumulates.

**MOSFETs (2 × IRLB3034).** Each is rated 195 A (package limit), 1.4 mΩ typical at 10 V gate drive.
Conduction loss 120² × 2 mΩ ≈ 29 W for 0.1 s = 2.9 J. Switching 120 A × 12 V over ~10 µs adds
about 7 mJ per edge, all of it in Q1, because Q3 turns on before it and off after it.

**Shunt.** 120² × 0.5 mΩ = 7.2 W for 0.1 s = 0.72 J in a 3 W part. Signal at 110 A is 55 mV,
inside the INA226's ±81.9 mV range; current resolution is 5 mA. The INA226 digitises it 13 mm from the
shunt and sends numbers to the ESP32 over I²C, so the distance to the ESP32 does not affect accuracy.
What does matter at 0.5 mΩ is the pads: this part has 2.6 mm terminals, and the datasheet (TRLM-256Z001A,
section 6) calls for 3.1 × 4.0 mm pads 1.3 mm apart with the sense traces leaving the middle of the inner
edges. Earlier rev B layouts used a generic 2512 footprint that touched only the outer ends of the
terminals, which puts terminal metal inside the measurement (my estimate: several percent high).

**Turn-off energy.** Battery leads (~1 µH) store ½·L·I² ≈ 7 mJ at 120 A. C18 absorbs it with a
rise of about 1 V (ΔV ≈ E / (C·V)); the TVS D3 is the backstop. The load leads' energy circulates
through D2.

**Accuracy.** The voltage step is now 110 A × 15 mΩ ≈ 1.6 V instead of 0.18 V, against the same
1.25 mV resolution, so resolution and noise matter about nine times less than on rev A. The
ground-return error also shrinks: the MOSFET source is 5 mm from the BATT− lug (≈ 0.05 mΩ of
copper) instead of crossing the board. Lead and contact resistance between the lugs and the
battery is still included in the reading and is still removed with the `lead` setting.

**Fuse.** Littelfuse 0498050.M (MIDI 498 series, 50 A), checked against the
[series datasheet](https://static.chipdip.ru/lib/600/DOC012600424.pdf). Its opening-time limits for 30–125 A parts are:

| % of rating | Minimum | Maximum |
|---|---|---|
| 150 % | 90 s | 3600 s |
| 200 % | 3 s | 100 s |
| 300 % | 0.3 s | 3 s |

- *Pulse:* the rating falls to about 94.5 % at 80 °C ambient (47 A), so 120 A is about 254 %. Even the
  300 % minimum of 0.3 s is longer than the 0.1 s pulse and the ~0.22 s one-shot limit. The pulse is
  1 440 A²s against a listed I²t of 13 000 A²s (11 %); a one-shot-limited pulse is about 24 %.
- *Both MOSFETs shorted, healthy battery:* 104 A is 208 %, so the fuse opens within 100 s. A 60 A fuse would
  sit at 173 %, where the datasheet does not guarantee that.
- *Both MOSFETs shorted, weak battery:* 85 A is 170 %, between the 150 % and 200 % rows, so there is no
  guaranteed limit under 100 s and it could take many minutes.

**Shorted MOSFET.** MOSFETs usually fail short, and the one-shot and the thermostat only remove gate drive,
so with a single MOSFET nothing but the slow fuse would stop the current. Rev B has two in series:

- Q1 is driven by the one-shot (LOAD_EN, GPIO6). Q3 has its own driver (LOAD_ARM, GPIO1). Current flows only
  while both are on.
- Before each pulse, firmware turns on Q3 alone and then Q1 alone for 25 ms and checks that no current
  flows. If one has shorted, it reports the fault and refuses to pulse, so a first failure is found before a
  second can matter.
- Outside a test, more than 3 A of discharge for 1 s raises the "load stuck on" fault, which also covers a
  battery plugged into a node whose MOSFETs have already failed.

Both MOSFETs failing at the same moment is still possible, and then only the fuse clears it: 100 s at about
1.1 kW is roughly 110 kJ into two 100 W resistors. Unplug the battery at once on a fast red blink.

**Weak batteries.** Firmware recognises an open load by its resistance (battery volts ÷ pulse amps above
0.16 Ω), not by low current, so a battery too weak to reach the usual current still gets a result. If it
collapses so far that the node resets during the pulse, the node reports "battery collapsed under load"
after it restarts and waits for the next scheduled test or a manual one.

## Check before trusting it

1. **Fuse part.** The timing above is for the Littelfuse 498 series only. Do not fit a generic fuse, or
   a higher rating if one blows: that makes a double MOSFET failure slower to clear. The datasheet gives no
   figure for ageing over many pulses, so inspect or replace the fuse if tests start failing.
2. **Load resistor pulse rating.** 100 W aluminium-housed wirewound resistors normally tolerate
   short overloads of this size, but check the pulse/overload figure for the exact part: each of
   two resistors sees about 600 W for 0.1 s (60 J).
3. **MOSFET stock.** Each board needs two Infineon IRLB3034PBF; LCSC had 519 on 2026-12-29. It is a
   hand-soldered part, so buying genuine ones from Digi-Key or Mouser is fine. Avoid unbranded clones at this
   current.
4. **Fuse height.** The fuse body is thicker than its blades, so each stud needs an M5 nut under
   the fuse as a spacer (bolt from below, nut, fuse, ring terminal, washer, lock nut).
5. **USB-only power.** On the bench, USB feeds the buck through D5. Before the buck starts, D5
   carries almost no current and drops about 0.2 V, so the buck sees about 4.8 V; under load it
   sees about 4.6 V. The LMR51430 normally starts at 3.9 V and is guaranteed to start by 4.5 V,
   then keeps running down to about 3.6 V. Only a port that sags below about 4.7 V could keep it
   from starting. If the node won't come up on USB alone, use a powered hub or connect a 12 V
   supply.
6. **First power-up.** Do the first pulses with a current clamp or scope on the load lead and a
   bench supply or a known-good battery, and feel the load bank, fuse and both MOSFETs for warmth.
7. **MOSFET legs.** The copper is not the limit: simulated on the real pours, the board's copper has about
   0.9 mΩ in the pulse path and dissipates about 13 W during a 120 A pulse (1.3 J). The hottest spot, the
   short neck at a MOSFET drain pin, warms by about 19 °C per pulse. The narrowest conductors are the
   MOSFETs' own legs, which I estimate warm by 20–40 °C and cool in between (the IRLB3034 package is
   rated 195 A continuous). Push both MOSFETs fully down onto the board before soldering so the legs are
   as short as possible, and fill the holes completely with solder.
8. **Stock.** On 2026-12-29 JLC had 152 ESP32-S3-WROOM-1-N4 and 184 SN74LVC1G123DCTR. If the ESP32 runs out,
   the -N8 version (C2913198) fits the same pads and runs the same firmware.
9. **Reversed battery.** The logic is protected by D4, but the power path is not: a reversed battery drives
   current through D3, the MOSFET body diodes and the load bank, and reverse-biases C18. The SB50 connector
   is what prevents this, so check polarity with a meter before the first connection.

## What you gain and what it costs

A 120 A pulse loads the battery like a robot does, so it exposes weak cells and bad internal
connections that a 12 A pulse can miss, and the larger voltage step makes each reading less
noisy. It is still not an Auto Meter replacement in one respect: there is no charge-and-retest
logic or CCA estimate, only resistance, voltage, a charge estimate and a verdict.

The price is a hotter, higher-energy fault case. With rev A a stuck MOSFET dissipates 144 W in
the resistor; with rev B it takes two failed MOSFETs, but then it is over 1 kW until the fuse opens. Mount the load bank on metal, away
from anything that burns, and fit the thermostat (it is required on this board, but it does not
protect against shorted MOSFETs).
