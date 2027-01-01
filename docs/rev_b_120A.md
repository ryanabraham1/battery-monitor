# The 120 A build

> **PCB rev C.** The 12 A and 120 A versions now use the same board. Layout changes and the reasons are in
> [review_response.md](review_response.md); currents, fuse and temperatures are in [requirements.md](requirements.md).

This build raises the test pulse from about 12 A to about 105–125 A (depending on the load bank), so
the battery is measured at a current close to what a robot actually draws. The logic, CAN,
USB and supply sections are the same as the 12 A build (`main` branch). Only R1, the fuse, the load and two sets of
firmware limits differ.

Nothing here has been built. The numbers below are calculations from datasheet-level figures I
could look up; the items in "Check before trusting it" are the ones I could not verify.

## What changed

| | 12 A build (`main`) | 120 A build (this branch) |
|---|---|---|
| Pulse current | ~12 A | ~105 A with 0.1 Ω, ~123 A with 0.083 Ω |
| Load (off-board) | 1 × 1 Ω 100 W | 2 × 0.2 Ω 100 W in parallel (or 3 × 0.25 Ω for the full 120 A) |
| Battery fuse (bolt-down MIDI) | 30 A | 40 A |
| Shunt R1 | 1 mΩ 8 W | 0.5 mΩ 9 W (INA226 full scale 163 A) |
| Time between tests | 10 s | 30 s |
| Battery / load wire | 10 AWG / 14 AWG | 6–8 AWG / 8 AWG |

Everything else, including the PCB, MOSFET, charger fuse, bulk capacitor and case, is shared.

## How the current flows

```
BATT+ ring terminal ─ stud J1 ══ MIDI fuse 40 A ══ stud J14 ─┬─ R1 0.5 mΩ ── VNODE ── LOAD+ lug
                                                            │                            │
                                         BATT+ voltage sense ┘                load bank 0.1 Ω (off-board)
                                                                                         │
BATT− lug ── Q1 source      Q1 drain ────────────────────────────────────────────── LOAD− lug
```

The battery's ring terminal sits directly on the fuse blade, so the 120 A never passes through
the J1 pad itself. Everything else on the board, including the voltage sense, is behind the fuse. The charger joins at VNODE through the
relay and F1, as before.

## Calculations

**Pulse current.** Loop resistance = load + battery + everything else. With a healthy 12 mΩ
battery, 0.5 mΩ shunt, ~1 mΩ fuse, ~1 mΩ MOSFET and ~4 mΩ of leads and contacts:

- 2 × 0.2 Ω (0.100 Ω): 12.7 V / 0.120 Ω ≈ **106 A**
- 3 × 0.25 Ω (0.083 Ω): 12.7 V / 0.103 Ω ≈ **123 A**

A weak 40 mΩ battery gives about 85 A and sags to roughly 9 V at its terminals, which the buck
converter (3.8 V minimum) rides through.

**Pulse energy.** 110 A × 11 V × 0.1 s ≈ 120 J per test, almost all of it in the load bank. If
firmware hangs with the pin high, the hardware one-shot still ends the pulse at ~220 ms (≈ 270 J).

**Copper.** Solved on the finished board by `tools/check_power.py`: 0.39 mΩ in the whole pulse loop, 5.7 W
during a 120 A pulse, and the hottest copper warms about 7–12 °C per pulse. Firmware enforces 30 s between tests,
so it never accumulates.

**MOSFET (IRL40SC228).** 0.5 mΩ typical, 0.65 mΩ maximum at 10 V gate drive, 360 A package limit.
Conduction loss is under 15 W for 0.1 s, about 1.4 J. R12 = 220 Ω switches the current over roughly
5–20 µs, which costs about 13 mJ or less per edge and stays inside the datasheet's 100 µs safe-area curve.

**Shunt.** 120² × 0.5 mΩ = 7.2 W for 0.1 s = 0.72 J in a 9 W part. Signal at 110 A is 55 mV,
inside the INA226's ±81.9 mV range; current resolution is 5 mA.

**Turn-off energy.** Battery leads (~1 µH) store ½·L·I² ≈ 7 mJ at 120 A. If all of it went into C18 (100 µF), the
supply node would rise from 12.7 V to about 17.5 V. C18 is an ordinary electrolytic, so its internal resistance adds a
short spike on top; the TVS D3 limits that, but its clamp voltage at full current (32.4 V) is about the buck
converter's 32 V limit, so there is little margin if the leads are long. Keep the battery pigtail to about 30 cm, and
measure this on the first pulse (check 5 below). The load leads' energy circulates through D2.

**Accuracy.** The voltage step is now 110 A × 15 mΩ ≈ 1.6 V instead of 0.18 V, against the same
1.25 mV resolution, so resolution and noise matter about nine times less than on rev A. The
ground-return error also shrinks: the MOSFET source is next to the BATT− lug (0.06 mΩ of
copper) instead of crossing the board. Lead and contact resistance between the lugs and the
battery is still included in the reading and is still removed with the `lead` setting. So is the fuse, because the voltage is
sensed behind it: about 1.3 mΩ cold, and more by the end of a 120 A pulse, when its element is hot. I have no figure for how
much more. Every pulse is the same, so calibrating against a known battery takes care of it; using the cold value
alone leaves the reading somewhat high.

**Fuse.** 120 A is 300 % of a 40 A fuse. Littelfuse's table for the 498 series gives at least 0.5 s at 300 %,
five times the pulse. A shorted MOSFET leaves about 106 A flowing, which most likely opens it
within 30 s, though the table only guarantees under 100 s; until it does, the load bank is absorbing over 1 kW.
With three 0.25 Ω resistors the fault current is about 123 A and the table guarantees 15 s. A 60 A fuse (the earlier choice) could take up to a
few minutes there.

## Check before trusting it

1. **Fuse brand.** The numbers above are for the Littelfuse 498 series (0498040.M). If you buy another
   brand, check its table for the same two points: at least 0.5 s at 120 A (300 %), and no more than 100 s at 80 A (200 %).
2. **Load resistor pulse rating.** 100 W aluminium-housed wirewound resistors normally tolerate
   short overloads of this size, but check the pulse/overload figure for the exact part: each of
   two resistors sees about 600 W for 0.1 s (60 J).
3. **Fuse fit.** The fuse body hangs 4 mm below its blades and sits in a slot in the board, with 0.6 mm to spare all round, so
   the blades lie flat on the pads. Body size is from Littelfuse's drawing (16 × 12 mm); measure another brand before buying.
4. **One-shot timeout.** Before connecting a battery, do check 1 in [review_response.md](review_response.md#still-to-be-checked-on-a-real-board).
5. **First power-up.** Do the first pulses with a current clamp or scope on the load lead and a
   bench supply or a known-good battery. Put a scope on C18 and confirm it stays under 32 V at turn-off. Check the load bank, fuse and MOSFET temperatures
   (`status` prints the four on-board sensors).

## What you gain and what it costs

A 120 A pulse loads the battery like a robot does, so it exposes weak cells and bad internal
connections that a 12 A pulse can miss, and the larger voltage step makes each reading less
noisy. It is still not an Auto Meter replacement in one respect: there is no charge-and-retest
logic or CCA estimate, only resistance, voltage, a charge estimate and a verdict.

The price is a hotter, higher-energy fault case. In the 12 A build a stuck MOSFET dissipates 144 W in
the resistor; here it is over 1 kW until the fuse opens. Mount the load bank on metal, away
from anything that burns, and unplug the battery if the LED flashes fast red.

The J13 thermostat (required on this board) only cuts the gate drive. It stops a firmware fault that keeps
firing pulses, but **not** a shorted MOSFET; only the fuse stops that. The 12 A build uses a series thermal cut-off
instead, because its fuse would never open; an equivalent for 120 A is not a cheap part.
