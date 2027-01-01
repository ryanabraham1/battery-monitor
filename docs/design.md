# FRC Battery IR Monitor Node — design document (12 A build)

> **Updated for PCB rev C.** Sections 1–5 explain the original 12 A design and still hold, except where a row says
> "rev C". The layout, fuse, shunt, MOSFET and pin numbers changed: see [review_response.md](review_response.md).

Inline node: charger → [node] → battery. Identifies the battery by NFC, measures internal
resistance with a 12 A / 100 ms pulse, reports over CAN. Scope of this revision: hardware only
(schematic, BOM, layout, fab files). Firmware and bring-up were dropped from scope on request.

All stock figures were read live from JLCPCB's parts library on 2026-11-14 (`tools/jlc.py`).

## 1. Deviations from the brief (read these first)

| # | Brief said | What is built | Why |
|---|---|---|---|
| 1 | TI INA228 | **INA226AIDGSR fitted**, INA228AIDGSR is a drop-in on the same footprint | INA228 stock is **0 at both JLCPCB and LCSC** today. KiCad's own INA228 symbol is derived from INA226 (same VSSOP-10 pinout). INA226 still meets ±0.5 mΩ — see §5. |
| 2 | Relay ≥ 30 A automotive | **Omron G2RL-1-E-DC12, 16 A SPDT** | Charger path carries 6 A (≤ 10 A pass-through). 16 A is ample, the part is in stock (900), and KiCad ships the exact Omron footprint. The fuse is sized to protect it (next row). |
| 3 | 30 A blade fuse | **Rev C:** bolt-down 30 A MIDI fuse for the battery, separate 10 A SMD fuse F1 for the charger | F1 protects the 16 A relay contacts. The bolt-down fuse removes the blade-holder contact resistance and lets the same PCB take the 120 A build. |
| 4 | SMBJ18A | **SMBJ20A** (same SMB footprint) | "Survive 20 V" conflicts with SMBJ18A, whose breakdown starts at 20.0 V. SMBJ20A: standoff 20 V, clamp 32.4 V; the buck is rated 32 V. |
| 5 | Prefer JLC "basic" parts | 22 of 47 distinct LCSC parts are basic | The ICs, connectors and relay only exist as extended parts. 20 of the 25 extended parts are SMT (each adds a one-off JLC feeder fee); the other 5 are hand-soldered through-hole. |
| 6 | IPC-2152 calc | IPC-2221B closed-form used | IPC-2152 is chart-based with no formula; 2221B is the conservative of the two for boards with adjacent pours. |

## 2. Block diagram

```
 BATT+ lug ─F2 30A─┬─R1 1mΩ shunt──┬──────── K1 (NC contact) ── F1 10A ── CHG+ lug
                   │   │  │        │ VNODE
        VBUS sense │   └──┴ INA226 ├── LOAD+ lug ─[1Ω 100W off-board]─ LOAD- lug ── Q1 ── GND
                   └─────────┘     ├── D4 ── VIN_PROT ── buck U4 ── 3V3
                                   │              ├── K1 coil ── Q2 ── GND
 BATT- lug ── GND ── CHG- lug      │              └── 470Ω ── 12V zener ── VDRV (gate driver)
                                   D3 TVS (behind fuse)

 ESP32-S3 ── LOAD_EN ── U5 one-shot (220 ms max) ── U6 gate driver ── Q1 gate
          ── RELAY_EN ── Q2            ── CAN TX/RX ── SN65HVD230 ── 2x RJ45 (daisy-chain)
          ── I2C1 + IRQ/RST ── PN532 header        ── USB-C (native USB serial / flashing)
          ── ADC ── on-board NTC next to Q1                              ── 3 status LEDs
```

## 3. Part selection

| Block | Part | LCSC | Stock | Reasoning |
|---|---|---|---|---|
| MCU | ESP32-S3-WROOM-1-N4 | C2913197 | 6 942 | As specified. Built-in TWAI (CAN) and native USB, so no USB-UART bridge. Radio is simply never initialised. |
| CAN | SN65HVD230DR | C12084 | 167 518 | 3.3 V transceiver named in the brief; JLC "preferred" part. |
| CAN connector | 2× Connfly DS1128-09 RJ45 | C86578 | 5 087 | **RJ45 over JST-XH**: ordinary Cat5 patch leads give a twisted pair, a latch and any length off the shelf. Pinout follows CANopen CiA 303-1 (1 = CAN_H, 2 = CAN_L, 3/7 = GND). Not a close call. |
| Termination | Rev C: 2 × 60.4 Ω with 4.7 nF to ground (split), 2×2 jumper header JP1 | C23090, C53987 | — | Fit both jumper caps on the end nodes only. |
| CAN filtering | Rev C: TDK ACT1210-510-2P common-mode choke, one PESD2CAN at each jack | C95572, C2687131 | 18 290 | The cable reaches the ESD part before anything else. |
| Current/voltage | INA226AIDGSR (INA228 alt.) | C49851 | 64 058 | See deviation 1. |
| Shunt | Rev C: Bourns CSS2H-3920R-1L00F, 1 mΩ 1 % 8 W 100 ppm | C4087295 | 1 060 | Sense traces leave the middle of each pad's inner edge, as in the datasheet. |
| Pulse switch | Rev C: IRL40SC228, 40 V, 0.65 mΩ max @ 10 V, TO-263-7 | C538127 | 4 170 | Surface mount, so the assembler fits it. Replaces the end-of-life IRLB3034. |
| Gate driver | UCC27517DBVR | C99395 | 19 889 | 4 A driver, TTL thresholds (3.3 V logic OK), under-voltage lockout holds the gate low at boot. |
| HW timeout | SN74LVC1G123DCTR one-shot | C123302 | 7 497 | Retriggerable monostable gates the driver; see §4.4. |
| Charger disconnect | Omron G2RL-1-E-DC12 on the **NC** contact | C58243 | 900 | **Relay over back-to-back MOSFETs**: de-energised = charger connected with zero firmware involvement, true isolation, no leakage, nothing to latch up when the charger voltage is above/below the battery. Coil only powered during a test (~35 s). |
| Relay driver | AO3400A + 1N4148W flyback | C20917 / C81598 | 1 M+ | Basic parts. |
| Buck | AP63200WU-7, adjustable, 500 kHz, 3.8–32 V in | C2071868 | 12 629 | Same pinout and feedback as the AP63201WU-7, which was out of stock on 31 Dec 2026; either fits. R28/R29 (196 k / 62 k) set 3.33 V; with C23 (100 pF), L1 (6.8 µH) and 2 × 22 µF these are the parts in the AP63200 datasheet's own 3.3 V table. 32 V rating covers the TVS clamp. |
| Protection | SMBJ20A, SS34 (reverse polarity), USBLC6-2SC6, PESD2CAN | C151922 / C8678 / C7519 / C2687131 | all > 40 k | SS34 in series with the logic supply only — the power path stays diode-free. |
| Battery fuse | Rev C: 30 A MIDI, bolted across J1 and J14 | – | – | Off-board part. |
| Power terminals | 5× M4 and 2× M5 plated lug pads with via rings | — | — | Bolt a 10 AWG ring lug straight to the board. No connector to source; current limit is the copper, not a terminal block. |
| NFC | 6-pin JST-XH (J11) to a PN532 breakout | — | — | I2C on its own bus (I2C1) so PN532 clock-stretching can't disturb INA timing. |

## 4. Power and thermal calculations

**4.1 Pulse.** Resting 12.7 V into 1 Ω + ~30 mΩ of battery, leads, fuse, shunt and FET → **≈ 12.3 A**.
Resistor: 151 W for 100 ms = **15 J per pulse**, 45 J for three. Worst case with firmware hung, the
one-shot cuts off at ~0.22–0.3 s → 45 J in one pulse. 100 W aluminium-clad wirewounds are typically
rated 5× power for 5 s (2 500 J), so there is > 50× margin — check the short-time overload figure of
the resistor you actually buy.

**4.2 MOSFET (IRL40SC228).** Conduction: 12.3² × 0.65 mΩ = 0.10 W for 0.1 s = 10 mJ — no heatsink needed.
Partial-enhancement fault (worst case 6 V × 6 A = 36 W for ≤ 0.3 s ≈ 11 J): the heat goes into the package and
the copper pour under it. Check on a scope that the gate reaches its full 10–12 V. Turn-off energy in lead inductance
(~5 µH): ½LI² ≈ 0.4 mJ against a 1275 mJ avalanche rating, and D2 (SS56C) freewheels it anyway.

**4.3 Shunt / fuse / relay.** Shunt: 0.1 W at 10 A, 0.15 W in the pulse, against 8 W. The 30 A fuse
carries the 12.3 A pulse indefinitely (41 % of rating). Relay coil 360 Ω → 33–40 mA; must-operate
voltage is 70 % of 12 V = 8.4 V, so with the SS34 drop the test works down to ~8.8 V battery.

**4.4 Hardware timeout.** `LOAD_EN` (GPIO47, 10 k pull-down) drives both B and /CLR of the one-shot.
Q follows the pin while it is high, but only for t = R14·C10 = 100 kΩ × 2.2 µF ≈ **220 ms**
(tolerance puts it at 180–300 ms, under the 500 ms limit). Q drives the gate driver. Reset state of
the pin is high-Z → pulled low → load off. R13 holds the gate low when the driver is unpowered.
A fresh pulse needs a new low→high edge, so a hung pin cannot hold the load on.

**4.5 Residual hazard — please act on this.** Nothing electronic protects against Q1 failing short
(MOSFETs fail short) or a firmware crash-loop re-triggering pulses: either puts ~150 W into the
resistor continuously. J13 lets a normally-closed thermostat on the resistor cut gate drive (covers
the firmware case). For the shorted-FET case, put a **≥ 15 A normally-closed thermostat or thermal
fuse (70–80 °C) in series with the resistor lead**, bonded to the resistor body.

**4.6 Copper.** Solved on the finished board by `tools/check_power.py`: the charger loop is 1.6 mΩ and
loses 0.16 W at 10 A; the pulse loop is 0.39 mΩ. Results are in [requirements.md](requirements.md#copper).

## 5. IR accuracy budget (target ±0.5 mΩ over 5–40 mΩ)

IR = (V1 − V2) / (I2 − I1). Differencing cancels bus-voltage offset, shunt offset, the node's own
supply current and the relay coil current.

| Term | INA226 (fitted) | INA228 (alt.) |
|---|---|---|
| Shunt LSB / counts at 12.3 A | 2.5 µV / 4 920 | 78 nV (±41 mV range) / 157 000 |
| Bus LSB | 1.25 mV | 195 µV |
| Gain error, max (each of V and I) | 0.1 % | 0.05 % |

| Error source | at 5 mΩ | at 40 mΩ |
|---|---|---|
| Bus quantisation, worst case ±1.25 mV on ΔV | ±0.10 mΩ | ±0.10 mΩ |
| INA gain (V + I) + calibration residual, ~0.4 % | ±0.02 mΩ | ±0.16 mΩ |
| Shunt drift, 100 ppm/°C × 20 °C | ±0.01 mΩ | ±0.08 mΩ |
| **Worst-case sum (INA226)** | **±0.13 mΩ** | **±0.34 mΩ** |
| Worst-case sum (INA228) | ±0.05 mΩ | ±0.22 mΩ |

Both meet ±0.5 mΩ, **but only after calibrating the shunt**: its raw 1 % tolerance alone is ±0.4 mΩ at 40 mΩ.

*Timing:* conversion time 1.1 ms for both channels with 4× averaging gives a V+I pair every 8.8 ms,
~11 pairs per 100 ms pulse. The firmware polls the conversion-ready flag and averages the pairs from
40 ms to the end of the pulse (about 6). The ALERT pin is wired to GPIO40 but not used. *Not verified:* I confirmed the INA226 LSBs, gain and offset limits against TI's
SBOS547; the 1.1 ms setting is from memory of the same table.

*Calibration plan (two constants in flash):*
1. **Current gain** — pass ~12 A through the node in series with a reference meter or 0.1 % 4-wire shunt; store measured/true.
2. **Zero offset** — the reading includes fixed series resistance the node cannot separate from the
   battery: the battery fuse (about 2.1 mΩ), SB50 contact, pigtails, and ~0.06 mΩ of board ground. VBUS is single-ended, so the
   negative side cannot be Kelvin-sensed. Measure one battery with a known-good reference
   (Battery Beak), store the difference, and subtract it. The copper part moves < 0.05 mΩ over 20 °C. Repeat this after changing the fuse: fuses differ from one to the next.

## 6. Layout (PCB rev C: 100 × 90 mm, 4 layers)

The layout was redone after an outside review; every comment and its fix is in
[review_response.md](review_response.md), and the stack-up, impedance and copper results are in
[requirements.md](requirements.md).

- **Top band, left to right:** BATT− lug → MOSFET → LOAD− lug → LOAD+ lug → relay → CHG+ / CHG− lugs.
- **Second row:** BATT+ stud → bolt-down fuse → second stud → shunt. The fuse body hangs in a slot in the board. INA226 sits directly below the shunt; its filter is bypassed (R4/R5 = 0 Ω, C1 not fitted).
- **Right:** buck converter and NFC connector. **Left edge:** ESP32 with its antenna at the edge.
- **Bottom edge:** USB-C under the ESP32, then the two RJ45 jacks.
- USB, CAN, shunt sense, buck, gate drive, one-shot and relay driver are laid by coordinates in `tools/gen_pcb.py`.
  Freerouting only routes the remaining slow signals, around that copper.
- Result: DRC 0 violations / 0 unconnected / 0 schematic-parity issues, with silkscreen checks on; ERC 0 errors, 0 warnings.

## 7. Open questions

1. **Charger behaviour:** does your charger restart cleanly after the relay drops it for ~35 s, and does it output voltage with no battery attached (which would keep the node powered and hide a battery swap)?
2. **Grounds:** the CAN ground wire ties every battery negative together, and USB ties it to the laptop. That is fine only if each charger output is isolated — worth confirming for your charger model.
3. **RJ45:** never plug a node into an Ethernet switch. Label the cables.
4. **Battery ID lifetime:** the node loses power when the battery is unplugged unless the charger holds it up. Firmware should clear the ID on any voltage collapse and require a new tap.
5. **INA228 or INA226?** If you want the INA228 specifically, order boards with U2 unpopulated and hand-fit it when stock returns.
