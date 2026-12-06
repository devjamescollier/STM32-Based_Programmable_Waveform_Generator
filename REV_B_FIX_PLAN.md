# Rev B Fix Plan: STM32-Based Programmable Waveform Generator

**Audience:** Claude Code, connected to a KiCad MCP server, working in this repository.
**Mission:** Fix every known issue in the Rev A design and produce a verified Rev B release package for JLCPCB: Gerbers, drill files, BOM and CPL. Firmware and documentation fixes are included.
**Out of scope:** placing the JLCPCB order. A human does that after reviewing your final report.

This plan comes from a static review of the Rev A files: the KiCad 10.0.5 project, PCB, schematic, Gerbers, JLCPCB BOM/CPL, `Software/main.c` and `README.md`. All coordinates come from those files. **Before editing anything, check each coordinate and net name against the live files.** If they disagree, trust the files, report the difference, and adapt.

---

## Kickoff prompt (paste into Claude Code)

```text
Read REV_B_FIX_PLAN.md completely before doing anything.
Then execute it phase by phase, in the order given in §4.
- Stop at every [GATE] and ask me; do not assume an option unless I say "use defaults".
- Never skip a [VERIFY] step. If one fails, stop and report.
- One fix ID per git commit on branch rev-b.
- Mark anything you cannot do with the available tools as [HUMAN] and give me exact click-by-click steps.
- Finish with the report described in §9.
```

---

## 0. Ground rules (apply throughout)

1. **Branch and backups.** `git switch -c rev-b` before any edit, and never commit to `main`. Commit after every fix ID with a message such as `HW-04: add Q3/Q4 gate bias resistors (R16, R17)`.
2. **The schematic is the source of truth.** Make every electrical change in the schematic first, then bring it into the PCB with *Update PCB from Schematic*. Never invent nets on the PCB.
3. **Minimal disturbance.** Don't move, rotate or reroute parts that no fix names, except where a fix needs the space. Log every incidental move in the changelog.
4. **No global autorouting.** Never rip up the whole board or run an autorouter on all nets. Route new or changed connections by hand-style segments only.
5. **Keep the net names the firmware relies on:** `PA0, PA8, PA9, PB0, PB1, PB2, PB4, PB5, PB6, PB7, PB9, PF2, SPI1_SCK, SPI1_MOSI, SYS_SWDIO, SYS_SWCLK, DAC, SQUARE, SIN/TRI, +3.3V, +5V, GND`.
6. **Rules stay as they are.** Never relax DRC/ERC rules to make checks pass. Keep min clearance 0.20 mm, min track 0.20 mm, vias 0.6/0.3 mm, copper-to-edge 0.5 mm. Never add a DRC exclusion without a one-line justification in the changelog. HW-18 removes the three existing `lib_footprint_mismatch` exclusions.
7. **File-edit safety.** Never edit `.kicad_sch` or `.kicad_pcb` on disk while KiCad has them open, unless your MCP tools go through KiCad's IPC API. Hand-editing S-expressions is a last resort: ask first, back up first, then open and re-save in KiCad and run ERC/DRC.
8. **Logging.** Keep `Hardware/RevB/CHANGELOG.md` with one entry per fix ID: what changed, the files touched, and the verification evidence.
9. **Coordinates.** Millimetres, KiCad absolute page coordinates, +X right, +Y **down**. The board outline is x 131.45 → 183.45, y 79.05 → 127.05 (52 × 48 mm, 2 layers, 1.6 mm).
10. **Verify parts.** Before writing any LCSC number into the BOM, confirm it matches the stated MPN, value, package and rating, and check stock. Prefer JLCPCB **Basic** parts where an equivalent exists. Numbers marked *(verified Dec 2026)* were checked when this plan was written; recheck stock anyway.

---

## 1. Rev A context (what you are editing)

**Repository layout (from README):**

```text
Hardware/KiCad_Files/STM32-Based_Programmable_Waveform_Generator.{kicad_pro,kicad_sch,kicad_pcb}
Hardware/KiCad_Files/Symbols/LM1117/LM1117.kicad_sym, Footprints/LM1117.pretty, 3D_Models/
Manufacturing/JLCPCB/{Waveform_Generator_Gerbers.zip, ..._JLCPCB_BOM.csv, ..._JLCPCB_CPL.csv}
Manufacturing/Gerbers/*, Manufacturing/Assembly/*-all-pos.csv
Software/main.c
README.md
```

**Signal and power flow.**

```text
USB 5 V → J2 → TH1 (250 mA polyfuse) → +5V
  +5V → U4 (LM1117-3.3) → +3.3V
  +5V → U5 (TLV2372) V+
U1 (STM32C031K6T6) → SPI → U2 (MCP4901 DAC, VREF = +3.3V)
U2 → U5A (unity-gain buffer) → two paths:
  sine/triangle: R1 560 Ω + C1 2.2 nF filter → SIN/TRI node → R3 6.8k
  square:        R2 4.7k → SQUARE node → R4 4.7k
  → U5B non-inverting input
U5B (gain 1 + R7/R8 = 1 + 10k/5.6k) → R15 49.9 Ω → C2 10 µF → J3
  R9 1 MΩ to GND at J3
Path select: Q3 (gate PB5) shorts SQUARE to GND; Q4 (gate PB9) shorts SIN/TRI to GND.
UI:
  SW1 (PA9, waveform), SW3 (PA8, mode), SW2 (NRST/PF2)
  RV1 (PA0, frequency or amplitude)
  LEDs: D1 sine (PB6), D3 triangle (PB4), D2 square (PB7), D4 amplitude (PB1), D5 frequency (PB2)
J1 = SWD header: 1 NRST, 2 GND, 3 SWCLK, 4 SWDIO, 5 +3.3V
```

**Copper.** There is one GND zone, on B.Cu only. The top layer has no pour. There are 40 vias (0.6/0.3 mm). Appendix C lists every bottom-layer signal trace.

Appendices A–C hold the full footprint table, the pin maps and the bottom-layer trace list.

---

## 2. Tooling: discover, baseline, fall back

### 2.1 Discover the MCP server's capabilities (do this first)

List every tool the KiCad MCP server exposes. Write `Hardware/RevB/mcp_capabilities.md` as a table with one row per capability, marking each Yes / No / Partial with the tool name:

| Capability | Needed for |
|---|---|
| Read schematic (symbols, fields, nets) | everything |
| Edit symbol fields (Value, Footprint, LCSC, MPN, Datasheet) | HW-01…HW-22 |
| Add or remove symbols, draw wires and labels | HW-02, 04, 05, 06, 09, 10, 13, 15 |
| Run ERC | all |
| Export netlist | VER-01 |
| Update PCB from schematic | Phase 3 |
| Move, rotate or flip footprints; change footprint | HW-01, 03, 12–21 |
| Create or delete tracks and vias; set width | HW-14–17 |
| Create, edit and refill zones | HW-16 |
| Add silkscreen text and graphics | HW-19, 20 |
| Edit board outline; add mounting holes | HW-21 |
| Run DRC (with zone refill) | all |
| Export Gerbers, drill, position, BOM, PDF, 3D render | VER-03…05 |

Then pick a strategy:
- **Full capability:** do everything through MCP.
- **Read/verify only:** apply the edits through the fallbacks in §2.3–2.5. Generate exact [HUMAN] steps for anything else, and still do every verification automatically.

### 2.2 Baseline (before any change)

Save these to `Hardware/RevB/baseline/`:

- ERC report, DRC report (JSON if supported), netlist, BOM, position file.
- A rendered top/bottom image of the PCB, if available.

Record how many errors and warnings each report contains. The baseline should show **0 DRC errors**, the 3 excluded `lib_footprint_mismatch` warnings, and 0 unconnected items. If it doesn't, stop and report.

### 2.3 `kicad-cli` fallbacks (check `kicad-cli version` and `--help`; flags vary by version)

```bash
P=Hardware/KiCad_Files/STM32-Based_Programmable_Waveform_Generator
kicad-cli sch erc   --format json --severity-all -o Hardware/RevB/erc.json  $P.kicad_sch
kicad-cli pcb drc   --format json --severity-all --schematic-parity -o Hardware/RevB/drc.json $P.kicad_pcb
kicad-cli sch export netlist -o Hardware/RevB/netlist.net $P.kicad_sch
kicad-cli sch export bom   -o Hardware/RevB/bom_raw.csv $P.kicad_sch   # add --fields incl. LCSC
kicad-cli pcb export pos   --format csv --units mm --side front -o Hardware/RevB/pos.csv $P.kicad_pcb
kicad-cli pcb export gerbers --board-plot-params -o Manufacturing/Gerbers/ $P.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm -o Manufacturing/Gerbers/ $P.kicad_pcb
kicad-cli sch export pdf -o Docs/Images/STM32-Based_Programmable_Waveform_Generator_Schematic.pdf $P.kicad_sch
```

If `--schematic-parity` or zone refill isn't available, say so. Then make sure zones are refilled before DRC and export, by MCP or as a [HUMAN] step: *Edit → Fill All Zones* (B), then save.

### 2.4 Scripting fallback for the PCB

Use whatever the installed KiCad supports:

- **Preferred:** the IPC API (`kicad-python`/`kipy`) with KiCad running.
- **Otherwise:** the legacy `pcbnew` SWIG module, if it is still present.

Make one change per script run, and run DRC after each.

### 2.5 [HUMAN] steps

Some operations may be impossible through your tools, typically:
- symbol placement and wiring in Eeschema
- *Update PCB from Schematic* (F8)
- interactive routing
- zone refill

For each one, write numbered, click-level steps for the user, including exact designators, values, net labels and target coordinates. Then **wait**. When the user confirms, re-run the relevant [VERIFY] automatically (netlist diff against Appendix F, ERC/DRC).

---

## 3. Decision gates: ask the user before Phase 2

Present all gates together in one message, with the recommendation first. If the user says "use defaults", apply the **Recommended** option for each.

### [GATE G1]: What load must the output drive? (risks 5, 13)

| Option | What changes | Result |
|---|---|---|
| **A, Recommended: high-impedance output** | Hardware unchanged except HW-07/08/09/10. Spec and silkscreen read "OUT, ≥10 kΩ load". | Correct into scopes and inputs ≥10 kΩ: high-pass corner ≤1.6 Hz at 10 kΩ, 0.016 Hz with no load. Into 50 Ω the corner is 159 Hz and the bottom of the swing clips. Documented, not fixed. |
| B: 50 Ω-capable | U5 → **AD8532AR** (pin-compatible dual, ±250 mA, 2.7–6 V; JLCPCB **C147941** *(verified Dec 2026)*). C2 → **470 µF 6.3–10 V** low-ESR aluminium or polymer, footprint `CP_Elec_6.3x7.7`, **+ toward R15**. R9 → **10 kΩ**. | Corner into 50 Ω ≈ **3.4 Hz**; unloaded 0.034 Hz; settling τ ≈ 4.7 s. Amplitude halves at a matched 50 Ω load. The AD8532's absolute maximum supply is **6 V**, so on +5V it relies on the VBUS TVS (HW-02). Limit the amplitude code to ~116 (FW-08) so the bottom of the swing isn't compressed while sinking ~15 mA. |

### [GATE G2]: Main front-panel control (risk 8)

RV1 is a Bourns TC33 set-and-forget trimmer. It isn't designed for daily turning and will wear out.

| Option | What changes |
|---|---|
| **A, Recommended** | RV1 → **Bourns PTV09A-4020F-B103**: 10 kΩ linear, 9 mm, through-hole, with shaft (LCSC **C5848782** *(verified Dec 2026)*). Footprint: KiCad `Potentiometer_THT:Potentiometer_Bourns_PTV09A-1_Single_Vertical` or the variant matching the datasheet drawing (verify pin pitch, board-lock tabs and shaft orientation). Through-hole assembly at JLCPCB or hand-solder. |
| B | Keep the TC33 and document it as a calibration trimmer. Accept the wear-out. |

### [GATE G3]: USB connector (risks 19, 20, 27)

| Option | What changes |
|---|---|
| A, minimal | Keep the Amphenol 10104110 micro-B. Add TVS D6 (HW-02). Mechanical weakness stays and is documented. |
| B | Micro-B with **through-hole shell anchors**. Pick a JLCPCB-assemblable part plus a matching KiCad footprint. Add D6. |
| **C, Recommended** | **USB-C receptacle** with through-hole shell legs: 6-pin power-only, or 16-pin with the data pins left unconnected. Add **two 5.1 kΩ Rd resistors (R21: CC1→GND, R22: CC2→GND)**; without them, C-to-C cables won't supply 5 V. Add D6. Keep the same edge location; J2 stays at the bottom edge. Verify the LCSC part, stock, footprint and courtyard. |

### [GATE G4]: Mounting holes (risk 34)

The corners are occupied: TP1 at top-left, J1 at top-right, J2 at bottom-left. Only the bottom-right corner looks free.

| Option | What changes |
|---|---|
| A | No holes (as Rev A). |
| **B, Recommended** | Extend the outline **5 mm on the left and right** (to 62 × 48 mm). Add 4× **M3** holes (`MountingHole:MountingHole_3.2mm_M3`), 3.5 mm from each edge, inside the new margins. J1 (top edge) and J2 (bottom edge) stay at their edges. JLCPCB price is unaffected below 100 × 100 mm. |
| C | Add 2× M2.5 holes only where a 3 mm keep-out radius fits today (bottom-right, plus one more if found). No outline change. |

### [GATE G5]: Reset button wetting current (risk 9, SW2)

| Option | What changes |
|---|---|
| **A, Recommended** | Add **R20 2.7 kΩ** from PF2 (NRST) to +3.3V near SW2. This puts about 1.2 mA through the contacts. |
| B | No change. Reset still works through contact resistance up to about 17 kΩ. |

### [GATE G6]: LED brightness and current (risk 33)

| Option | What changes |
|---|---|
| **A, Recommended** | R6, R10, R12, R13, R14 → **1 kΩ**, about 1.3 mA per red LED. This also shrinks the current steps on the shared 3.3 V rail, which is the DAC reference. |
| B | Keep 220 Ω (about 6 mA each). |

---

## 4. Execution order

| Phase | Content | Exit criteria |
|---|---|---|
| 0 | §2.1 discovery, §2.2 baseline, branch `rev-b` | Capability table committed; baseline matches §2.2 |
| 1 | §3 gates answered | Decisions recorded in CHANGELOG |
| 2 | Schematic edits: HW-01…HW-13, HW-15, HW-18, HW-19 (designators/values), HW-22 | **ERC: 0 errors.** Netlist diff matches Appendix F |
| 3 | Update PCB from Schematic; place new and changed footprints (§5 placement targets) | All footprints placed; ratsnest only for new connections |
| 4 | Layout rework: HW-14, HW-15 (placement), HW-16, HW-17, then route every new connection | **DRC: 0 errors, 0 unconnected, 0 parity issues** |
| 5 | Mechanical and silkscreen: HW-19 (labels), HW-20, HW-21, HW-23 | DRC still clean; silk not over pads |
| 6 | Release package: VER-01…VER-06 | All checks pass |
| 7 | Firmware: FW-00…FW-11 | Builds for STM32C031K6Tx with 0 warnings at `-Wall -Wextra` |
| 8 | Docs: DOC-01…DOC-03 | README and CHANGELOG consistent with Rev B |
| 9 | Final report (§9) | Delivered to the user |

---

## 5. Hardware fixes

Each fix has the same structure: **Why**, **Schematic**, **PCB**, **Parts** and **Verify**. New designators are fixed here so the netlist checks in Appendix F are deterministic:

| Designator | Purpose |
|---|---|
| R16, R17 | Q3/Q4 gate bias |
| R18, R19 | Button series resistors |
| R20 | NRST pull-up (G5) |
| R21, R22 | USB-C CC resistors (G3-C) |
| C12 | DAC VREF bypass |
| C13 | NRST bypass at U1 |
| C14 | U5B feedback capacitor |
| D6 | VBUS TVS |
| D7 | Output TVS |
| F1 | Renamed from TH1 |
| H1–H4 | Mounting holes (G4) |

### HW-01: Replace the LM1117 with a ceramic-stable LDO; make C7 ceramic (risks 11, 25, 26)

**Why.**
- **Stability.** TI's LM1117 needs a 0.3–22 Ω ESR output capacitor. About 7 µF of low-ESR ceramic (C5, C6, C10) sits in parallel with the 10 µF tantalum C7, so above about 13 kHz the output looks like a near-zero-ESR capacitor and stability margin is lost.
  - Note: **making C7 larger does not fix this.** The ceramics still dominate the impedance near the loop crossover. This corrects an earlier suggestion.
- **Dropout.** The LM1117 also needs about 1.1–1.2 V of headroom, so on weak USB ports the 3.3 V rail (which is the DAC reference) sags.

**Fix.** Replace U4 with **ST LDL1117S33R**: LCSC **C435835** *(verified Dec 2026)*, SOT-223, 1.2 A.
- **Pin-compatible:** pin 1 GND, pin 2 VOUT, pin 3 VIN, tab = VOUT, identical to the LM1117 fixed-voltage version.
- **Ceramic-stable:** ST suggests 1 µF in / 4.7 µF out with X5R or X7R.
- **Robust input:** 2.6–18 V operating input, 20 V absolute maximum.
- **Low dropout:** 350 mV typical at 1.2 A, so only tens of mV at this board's ~40 mA.
- **Low quiescent current:** 250 µA typical (the LM1117 is about 5 mA).

**Schematic.**
- U4: set Value `LDL1117S33R` and the LCSC/MPN/Datasheet fields. Either keep the project symbol, since its pin numbers already match, or swap to KiCad `Regulator_Linear:LD1117S33TR_SOT223` (pin 1 GND, 2 VO, 3 VI). Footprint stays `Package_TO_SOT_SMD:SOT-223-3_TabPin2`.
- C7: change to `Device:C`, Value `10u`, footprint `Capacitor_SMD:C_1206_3216Metric`, part **Samsung CL31A106KAHNNNE 10 µF 25 V X5R 1206, LCSC C9807**. This is the same part as C2, so it adds no new BOM line.
- Optional: remove the project-local LM1117 symbol and footprint libraries once nothing references them.

**PCB.**
- U4 footprint is unchanged.
- C7 changes footprint from Kemet-A (pads ±1.35 mm) to 1206 (pads ±1.475 mm) at the same centre (146.898, 115.95). Pad 1 = +3.3V on the left, pad 2 = GND on the right. Re-attach the existing traces.
- Widen the +3.3V traces here in the same step (HW-17).

**Verify.**
- Netlist: U4.1 = GND, U4.2 = +3.3V (both pad "2"s), U4.3 = +5V.
- DRC clean.
- [HUMAN, datasheet check] Open ST's current LDL1117 datasheet, "Stability plan" figures. Confirm that the total ceramic output capacitance on +3.3V (C7 10 µF + C6 10 µF + about 0.3 µF of 100 nF parts; roughly 14–20 µF effective at 3.3 V) is inside the stable region. If it isn't, reduce C7 to 4.7 µF (0805/1206 X5R) and re-verify.

### HW-02: VBUS TVS diode D6 (risk 19)

**Schematic.** Add D6, a unidirectional TVS:
- **Cathode** on the VBUS net (J2 VBUS / F1 input side, *before* the polyfuse). **Anode** to GND.
- Add a net label `VBUS` to this net.
- Part: **SMF5.0A**, SOD-123FL. Footprint `Diode_SMD:D_SOD-123F`. LCSC **C669056** (MCC SMF5.0A-TP), alternatives C3035812 / C1509112 *(verified Dec 2026; check stock)*. Ratings: VRWM 5 V, VBR ≥ 6.4 V, VC 9.2 V at 21.7 A.
- If chargers delivering up to 5.5 V are expected, use **SMF6.0A** (VRWM 6 V) instead. Both clamp well below the LDL1117 (20 V) and TLV2372 (16 V) absolute maximums. With G1-B (AD8532, 6 V absolute maximum), note the residual risk in the changelog.

**PCB.**
- Put D6 within about 3 mm of J2's VBUS pin (Rev A: J2.1 at (136.80, 122.15); the VBUS trace runs to the F1 pad at (139.10, 118.60)).
- Connect the GND pad straight to J2's ground/shield copper (the GND trace at x ≈ 134.45 runs from y 116.25 to 125.0) or to a new GND via within 1 mm.
- Keep the loop VBUS pin → D6 → GND → J2 shield as small as possible.

**Verify.** D6.K on `VBUS`, D6.A on GND; DRC clean.

### HW-03: C8 to 4.7 µF tantalum, with a polarized symbol (risks 27, 32)

**Why.**
- VBUS capacitance at attach is currently 10 µF + 0.1 µF, up to about 11.1 µF at tolerance, against USB 2.0's 10 µF limit.
- C8's ESR also damps plug-in ringing, so keep it a tantalum.
- The LDL1117 needs only 1 µF at its input.

**Schematic.**
- C8 → `Device:C_Polarized`, pin 1 = + on +5V. Value `4.7u`.
- Part **Kyocera AVX TAJA475K016RNJ**, 4.7 µF 16 V A-case, 4 Ω ESR. LCSC **C7187** *(verified Dec 2026)*.
- The footprint is unchanged (`CP_EIA-3216-18_Kemet-A`).

**PCB.** No placement change. Confirm the silkscreen anode mark is next to pad 1 (+5V, the right-hand pad at rotation 180°).

**Verify.** VBUS capacitance with tolerance = 4.7 × 1.1 + 0.1 ≈ **5.3 µF ≤ 10 µF**. Record it in the changelog. Under G3-C the same limit applies.

### HW-04: Bias the Q3/Q4 gates so exactly one path is always muted (risk 12)

**Why.** The output divider only works when **one** of SQUARE or SIN/TRI is grounded.
- With **both** MOSFETs off (floating gates during power-up, reset or programming), no DC path to ground remains. The U5B + input then sits at the full DAC voltage, giving ≈ 3.97 V at U5B (versus ≈ 1.55 V normally) and gain 2.4× instead of 0.94×. The result is a +2.4 V step at J3 that takes about 10 s to decay, plus clipping.
- With floating gates partly on, the level is unpredictable.

**Schematic.**
- **R16 = 100 kΩ** from PB5 (Q3 gate) to GND. Q3 is off at reset, so the square path is active.
- **R17 = 100 kΩ** from PB9 (Q4 gate) to **+3.3V**. Q4 is on at reset, so SIN/TRI is muted.
- This makes the reset state equal the firmware's power-on default (square), so there is no step when the firmware takes over. FW-11 keeps PB9 high from the first instruction.
- Parts: 100 kΩ 1% 0805, JLCPCB Basic.

**PCB.**
- **R16:** Q3 gate is at (150.47, 91.58) and source/GND at (150.47, 89.67). Place R16 vertically (rotation ±90) at about **(152.3, 90.63)**; its pads land at y ≈ 89.72 and 91.54, level with the two Q3 pins, and short horizontal stubs connect them. The silkscreen texts "By James Collier" (155.35, 89.15) and "FIGHT ON!" (155.4, 91.55) may overlap; move the texts, not R16.
- **R17:** there is no +3.3V copper near Q4. Place R17 on the west side of U1, between the PB9 trace near U1 pin 1 (148.42, 106.42) and the +3.3V trace at U1 pin 4 (148.42, 108.82). Coordinate this with C5's new position (HW-14).

**Verify.** Netlist per Appendix F. FW-11 sets PB9 high and PB5 low at GPIO init, and orders mute changes "make before break".

### HW-05: Button networks for SW1 and SW3: wetting current and real debounce (risks 9, 10)

**Why.**
- **Wetting current:** SW1 and SW3 currently carry about 0.41 mA, below the switch's 1 mA minimum rating.
- **Release bounce:** C3 and C9 sit directly across the contacts, so any re-closure on release discharges them instantly.

**New values** (per button; internal pull-up ≈ 40 kΩ stays enabled):

| Item | SW1 (PA9) | SW3 (PA8) | Value |
|---|---|---|---|
| Pull-up | R11 | R5 | 10 kΩ → **2.7 kΩ** |
| Debounce capacitor | C3 | C9 | 100 nF → **330 nF X7R 0805** |
| **New** series resistor | **R18** | **R19** | **330 Ω**, between the switch and the node |

**Resulting behaviour:**
- Contact current ≈ **1.15 mA**.
- Pressed level ≈ **0.38 V**, a solid logic low.
- Release time constant ≈ **0.83 ms**.
- Re-closure discharge time constant ≈ **0.11 ms**, so µs-scale contact blips no longer reach the threshold.

**Schematic.**
- Split each button net: create `SW1_RAW` (both SW1 pin-2 pads, R18 pin 2) and `SW3_RAW` (both SW3 pin-2 pads, R19 pin 2).
- `PA9` keeps U1 pin 19, R11, C3 and R18 pin 1. `PA8` keeps U1 pin 18, R5, C9 and R19 pin 1.

**PCB, SW1.**
- Delete the PA9 segment from C3 pad 1 (171.05, 111.25) to SW1 pin 2 (173.80, 111.2).
- Place R18 so it bridges node → SW1 pin 2. There's only 2.75 mm between C3 and SW1, so shift C3 and R11 west by about 1.5 mm, or place R18 just below.
- The two SW1 pin-2 pads are internally connected; the 6.5 mm trace between them can stay on `SW1_RAW`.

**PCB, SW3.** PA8 currently passes *through* SW3's pins on its way to R5 at (175.35, 119.9). Restructure it:
- U1 pin 18 → C9 → R19 → `SW3_RAW` → SW3. Remove the PA8 copper that touches the SW3 pads.
- Move **R5 next to C9** (around x 161–163, y 121–122). Tap +3.3V from the 0.5 mm +3.3V trace that runs along y = 125.15 (from U4's tab at 148.7 to 176.5).
- SW3's pads then connect only to R19.

**Verify.** Netlist per Appendix F. FW-06 adds firmware debounce on top of this.

### HW-06: [GATE G5] SW2 / NRST pull-up R20 (risk 9)

If G5 = A: add **R20 = 2.7 kΩ** from PF2 to +3.3V. Place it near SW2, tapping +3.3V at J1 pin 5 (181.20, 83.70) or the nearest +3.3V copper.
- Combined with HW-15's capacitance (≈110 nF), the reset release time constant ≈ 0.3 ms. That's fine.
- The ST-Link's open-drain reset can sink 1.2 mA.

### HW-07: Equalize the path gains and set 3.0 Vpp (risks 13, 14)

**Why.**
- **Unequal paths:** the sine path gain is 0.390 and the square path 0.420, so the amplitude and DC level jump when the waveform changes.
- **Wrong maximum:** neither path gives the advertised 3.0 Vpp.

**Schematic.**
- **R2: 4.7 kΩ → 5.9 kΩ** (E96, 1%). Square path = 0.3908, sine path = 0.3897, a 0.3% match.
- **R7: 10 kΩ → 7.87 kΩ** (E96, 1%), keeping R8 = 5.6 kΩ. U5B gain becomes 2.405.

**Result,** with FW-08's amplitude cap (DAC codes 4…252, 3.197 Vpp at the DAC):

| Quantity | Value |
|---|---|
| Sine, unloaded | **2.997 Vpp** |
| Square, unloaded | **3.005 Vpp** |
| U5B DC level | 1.547 V (both paths; the sine↔square DC step disappears) |
| U5B swing | 0.048 V → 3.045 V |

This **supersedes** an earlier suggestion of R7 = 6.8 kΩ or R8 = 8.2 kΩ, which gives only about 2.8 Vpp.

**PCB.** Value-only changes, unless R7/R8 move under HW-16.

**Verify.** Recompute the numbers above from the final values and record them in the changelog.

### HW-08: Stronger reconstruction filter (risk 7)

**Schematic.** **C1: 2.2 nF → 4.7 nF C0G/NP0 0805, 50 V, ±5%.**
- The filter corner moves from 135 kHz to **63.4 kHz**.
- Loss at 20 kHz is −0.4 dB, against the new FW-09 maximum of 20 kHz.
- At 20 kHz the 180 kHz sampling image drops from about −23 dBc to about **−28 dBc**.
- C0G is mandatory here (no voltage coefficient).

**PCB.** Value only. The footprint stays at (146.2, 94.525).

### HW-09: U5B feedback capacitor (risk 24)

**Schematic.** Add **C14 = 10 pF C0G 0805** directly across R7, between U5B's inverting input and its output.
- This puts a pole at about 2.0 MHz with R7 = 7.87 kΩ.
- It cuts pickup on the long inverting-input node and adds phase margin.

**PCB.** Place C14 alongside R7, with both ends ≤ 1 mm from R7's pads. If HW-16 relocates R7/R8 next to U5, move C14 with them.

### HW-10: Output TVS D7 at J3 (risk 18)

**Schematic.** Add **D7, bidirectional TVS SMF5.0CA**, between the J3 signal net (label it `OUT`) and GND.
- Footprint `Diode_SMD:D_SOD-123F`. LCSC **C364279** (MDD), alternative C914432 (MCC) *(verified Dec 2026)*. VRWM ±5 V; the signal is at most ±1.55 V (±1.9 V under G1-B).
- Its capacitance (hundreds of pF) with R15 sets a corner above 1 MHz, so it doesn't affect the signal.
- Confirm leakage at 2 V is ≪ 1 µA in the datasheet. It sits in parallel with R9.

**PCB.**
- Suggested start: D7 vertical at about **(176.6, 99.0)**, between R9 (174.0) and J3 (179.1).
- The signal pad sits on the y = 100.2 output trace. The GND pad gets a short trace to J3 pin 1 (179.10, 97.70) plus a GND via.

### HW-11: [GATE G1] Output stage

- **G1-A:** nothing beyond HW-07/08/09/10. The silkscreen says "OUT ≥10 kΩ" (HW-20); the README is updated (DOC-01).
- **G1-B:**
  - U5 → AD8532AR (C147941).
  - C2 → 470 µF electrolytic/polymer, polarized, + toward R15. Footprint `Capacitor_SMD:CP_Elec_6.3x7.7`, placed between R15 (162.4, 98.2) and J3. Move LEDs and resistors only if the courtyard demands it.
  - R9 → 10 kΩ.
  - FW-08 amplitude cap → 116.
  - Record in the changelog that the TVS clamp (9.2–10.3 V) exceeds the AD8532's 6 V absolute maximum under a full surge.

### HW-12: [GATE G2] RV1 replacement

- **G2-A:** change RV1 to PTV09A-4020F-B103 (C5848782) with the verified PTV09A footprint, kept at the right edge near (179.35, 116.15).
- **Keep:** pin 1 → +3.3V, wiper → PA0, pin 3 → GND.
- **Rotation direction:** confirm with the datasheet that clockwise rotation *raises* the wiper voltage. If it doesn't, swap the two end connections in the schematic; don't invert in firmware.
- **Clearance:** check the courtyard against SW1 (106.7–111.2), SW3, R5 and the board edge. Shaft and knob must clear J3 and the buttons.

### HW-13: [GATE G3] USB connector

- **G3-A:** keep J2.
- **G3-B:** swap the footprint and part; re-route VBUS and GND, keeping D6 within about 3 mm.
- **G3-C:** USB-C (as described in G3), with **R21 and R22 = 5.1 kΩ 1%** from CC1 and CC2 to GND, placed within 5 mm of the connector.
  - VBUS pins (all) → `VBUS`. GND pins and shell → GND, via stitching to both pours.
  - Leave the D+/D− pins unconnected, with no-connect flags.
  - Keep the connector's mating face flush with the bottom edge per its datasheet.

**Verify.** Netlist; DRC; the courtyard doesn't overlap C8, C10, F1 or D6.

### HW-14: Decoupling placement and ground returns (risk 21)

Rule for every bypass capacitor in this design: **a ground via within 1 mm of the capacitor's ground pad, a ground via within 1 mm of the IC's ground pin, and no bottom-layer signal trace between those two vias.** If the capacitor's ground pad can connect to the IC's ground pin on the top layer in ≤ 3 mm, do that as well.

| Capacitor | Rev A problem | Rev B target |
|---|---|---|
| **C5** (U1 VDD/VDDA, pin 4) | Its ground via is 5.7 mm from U1 pin 5's via | Move C5 **right beside pins 4/5**. Suggested start: rotation 90° at ≈ **(146.6, 109.2)**, pad 1 (+3.3V) toward pin 4 (148.42, 108.82), pad 2 (GND) toward pin 5 (148.42, 109.62), sharing the existing via at (146.45, 110.60). Watch clearance to the +3.3V vertical trace at x = 145.545 and to R17. |
| **C6** (10 µF bulk) | Its ground relies on C5's via | Add a dedicated GND via within 1 mm of C6 pad 2 (143.30, 106.95). |
| **C10** (U2 VDD, pin 1) | It is 4.7 mm from the pin, and its ground returns near the USB connector (≈18 mm from the DAC's ground via) | Move it so pad 1 is ≤ 1.5 mm from U2 pin 1 (134.09, 109.25). Suggested start: rotation −90° at ≈ **(134.1, 111.9)**. New GND via ≤ 1 mm from pad 2. **Detach** C10's ground from the C8 → J2 ground trace. |
| **C12, new** (U2 VREF, pin 6) | VREF had no local capacitor | **100 nF X7R 0402** directly across **pin 6 (136.63, 104.30) and pin 7 / VSS (135.36, 104.30)**, just above the package. Reroute the existing pin-5/pin-7 ground traces and the via at (137.00, 102.20) as needed. GND via ≤ 1 mm from C12's ground pad. |
| **C11** (U5 V+, pin 8) | Its ground via (143.70, 98.75) is 12.6 mm from pin 4's via (134.00, 90.75) | Move pin 4's via to ≤ 1 mm from **U5 pin 4 (134.01, 93.30)**. Move C11's via to ≤ 1 mm from its pad 2. Remove or reroute the SIN/TRI bottom-layer segment at x = 139.85 (y 89.95–95.45) so the plane path between the vias is unbroken. Optionally add a second 100 nF at pin 4 tied to +5V by a short trace if space allows. |

**Verify.**
- Report, for each IC supply pin, the distance from the capacitor pad to the pin and from via to via.
- Target: via-to-via ≤ 6 mm for U5 (pins 4 and 8 are on opposite corners) and ≤ 3 mm for U1 and U2.

### HW-15: NRST capacitor at the MCU (risk 22)

**Why.** C4 sits about 56 mm of trace and 4 vias from U1's reset pin (pin 6), on a 67 mm high-impedance net.

**Schematic.**
- Add **C13 = 100 nF X7R 0402** from PF2 to GND, **at U1 pin 6** (ST's reference placement).
- Change **C4 to 10 nF X7R 0805**. It stays at SW2/J1 for ESD and bounce, keeping the total at about 110 nF so reset timing is unchanged.

**PCB.**
- Place C13 within 1.5 mm of U1 pin 6 (148.42, 110.42), on the west side; pin 6's trace leaves eastward under the package.
- Ground C13 to the via at (146.45, 110.60) or a new one ≤ 1 mm away.
- Optionally shorten the PF2 route.

### HW-16: Ground-plane integrity and analog routing (risks 23, 24)

1. **Add a top-layer GND pour.**
   - F.Cu zone, net GND, covering the whole board inset 0.5 mm from the edge.
   - Clearance 0.25 mm, minimum width 0.2 mm, thermal reliefs on through-hole pads, **remove islands**.
   - Lower priority than any future zone.
2. **Stitching vias.**
   - GND vias (0.6/0.3 mm) roughly every 5 mm where space allows.
   - A row along all four edges about 1.5 mm in.
   - A ring around the analog area: U2, U5, R1–R4, C1, Q3/Q4, R7/R8, R15, C2, J3.
3. **Shorten the U5B inverting-input node.**
   - Move **R7, R8 and C14** to sit beside U5 pins 5–7 (bottom row: pin 5 (134.01, 98.25), pin 6 (135.28, 98.25), pin 7 (136.55, 98.25)).
   - Put R8's ground via ≤ 1 mm away.
   - Route `Net-(U5B--)` **on the top layer only, total ≤ 5 mm**. Rev A has 7.9 mm of it on the bottom layer.
4. **Minimise bottom-layer signal routing** (Rev A list in Appendix C). In priority order:
   - **SPI1_SCK** (19.0 mm on B.Cu): move to the top layer, or limit to one short hop (≤ 5 mm). It must **not** pass under U5, R1–R4, C1, Q3/Q4 or the U5B feedback parts.
   - **U5B output, `Net-(R15-Pad2)`** (12.6 mm on B.Cu): move to the top if practical.
   - **PF2** (21.9 mm), **PA0** (11.8 mm), **+5V** (11.3 mm), **SPI1_MOSI** (10.5 mm): shorten or move to the top where space allows.
   - For every remaining bottom-layer segment longer than 3 mm, add stitching vias on both sides so the bottom pour isn't cut into islands or long slots.
5. **Refill all zones.** Confirm there are no isolated islands and no acute copper slivers below 0.25 mm.

**Verify.**
- DRC clean.
- Report every bottom-layer signal segment longer than 5 mm that remains, with a justification for each.

### HW-17: Widen the +3.3V feed (from the C5/C7 review)

Rev A feeds U1, U2, C5, C6 and C10 **only** through about 11 mm of **0.2 mm** trace: U4 pin 2 (148.70, 118.85) → C7 pad 1 (145.545, 115.95) → x = 145.545 vertical → C5 pad 1.

- Widen that path to **≥ 0.4 mm** (0.5 mm preferred).
- Optionally add a second connection from the U4 tab's +3.3V trace (y = 125.15) toward the U1/U2 cluster.

### HW-18: Footprint mismatches; rename TH1 → F1 (risk 31, plus the designator prefix)

**Cause.** Rev A footprints **TH1, R7 and C9** have their internal geometry rotated 180°: pad 1 sits at +x in footprint-local coordinates instead of the library's −x. This is what triggers the three excluded `lib_footprint_mismatch` warnings.

**Fix.** For each part:
1. *Update Footprint from Library*.
2. **Immediately add 180° to its rotation**, so pads 1 and 2 land back where they were:
   - TH1/F1: 0° → 180°
   - R7: −90° → 90° (if not relocated by HW-16)
   - C9: 180° → 0°
3. DRC must show no shorts.

Then delete the three exclusions from the project file.

**Rename** TH1 → **F1** in the schematic and PCB (the project's used-designators list shows F was the original prefix). Set Datasheet to the Littelfuse 1206L series URL. LCSC stays **C99561**.

### HW-19: LEDs: designator order, resistor values, labels (risk 33; G6)

- **Swap designators D2 ↔ D3** (and R13 ↔ R14 to keep the pairs aligned), so that from top to bottom:
  - D1 / R12 = sine (PB6)
  - D2 / R13 = triangle (PB4)
  - D3 / R14 = square (PB7)

  These are designator changes only. Pins and nets stay physically as they are.
- **G6-A:** R6, R10, R12, R13 and R14 → **1 kΩ 1% 0805** (JLCPCB Basic).
- **Silkscreen** next to each LED: `SIN`, `TRI`, `SQR` (D1–D3, at x ≈ 167.6, y 104.7 / 107.0 / 109.3) and `AMP`, `FREQ` (D4 at (153.64, 119.43), D5 at (156.15, 119.49)).

### HW-20: Silkscreen and identification (risks 33, 37)

Add:
- **J1** pin labels `RST GND CLK DIO 3V3` (pins 1→5) and a pin-1 marker.
- **J3:** `OUT` / `GND`, plus "≥10 kΩ" under G1-A.
- **Buttons:** `WAVE` (SW1), `RESET` (SW2), `MODE` (SW3).
- **RV1:** `ADJ`.
- **J2:** `5V USB`.
- **Test points:** `GND DAC SIN SQR` if not already legible.
- `Rev B`, plus the date.

Keep the author and "FIGHT ON!" texts, moving them if they collide. Silk must not overlap pads, and its line width must be ≥ 0.15 mm, with text height ≥ 1.0 mm.

### HW-21: [GATE G4] Mounting holes and fiducials (risk 34)

- Apply the chosen G4 option. Holes are non-plated, or plated and tied to GND (state which), with a keep-out matching the footprint.
- **Under G4-B:** move the Edge.Cuts left and right lines out by 5 mm. Check that J1 and J2 stay at their edges, and re-run the copper-to-edge DRC.
- **Optional:** 3× `Fiducial:Fiducial_1mm_Mask2mm` in an L pattern, if space allows.

### HW-22: Schematic hygiene (risks 32, 37)

- Every assembled symbol gets fields **LCSC**, **MPN** and **Datasheet**, with nothing empty.
- Normalise values ("100nF" → "100n" on C11).
- C8 uses `C_Polarized` (HW-03). C7 is now ceramic (HW-01).
- Title block: Rev **B**, date, company/author.
- ERC: 0 errors. Every warning is listed and justified in the changelog (e.g., the PWR_FLAG on new power nets).

### HW-23: Clearance margin (risk 35; optional)

After Phase 4, list every copper-to-copper gap below 0.25 mm. Where it's trivial (no reroute cascade), nudge it to ≥ 0.25 mm. Don't change the 0.20 mm rule.

---

## 6. Firmware fixes (`Software/`)

### FW-00: Make the firmware buildable

Rev A ships only `main.c` (no `main.h` or `.ioc`). Create a reproducible project that compiles for **STM32C031K6Tx**:

- **Preferred:** CMake + `arm-none-eabi-gcc` + STM32CubeC0 (HAL, CMSIS device headers, startup file and linker script from the CubeC0 templates), under `Software/firmware/`.
- **Otherwise:** a CubeMX `.ioc` regenerated by the user [HUMAN].

**Pin configuration** (LQFP32, matches the Rev A/B PCB):

| Pin | Function |
|---|---|
| PA0 | ADC1_IN0 (RV1 wiper) |
| PA7 | SPI1_MOSI (AF) |
| PB3 | SPI1_SCK (AF) |
| PB0 | GPIO output, DAC CS, idle **high** |
| PB5 | GPIO output, Q3 gate, init low |
| PB9 | GPIO output, Q4 gate, init **high** |
| PB1, PB2, PB4, PB6, PB7 | GPIO outputs, LEDs |
| PA8, PA9 | Inputs with pull-up (buttons) |
| PA13, PA14 | SWD |
| PF2 | NRST |

PA14 doubles as BOOT0; don't reconfigure it.

### FW-01: Clock configuration (risk 1)

Replace `SystemClock_Config()`. **Remove** the PLL setup and `HAL_PWREx_ControlVoltageScaling`; the C031 has neither. Target clocks:
- SYSCLK = HSI48 ÷ 1 = **48 MHz**
- HCLK = 48 MHz, PCLK = 48 MHz
- Flash latency **1 wait state**

Take the exact field and macro names from STM32CubeC0 (CubeMX output or a C0 example); the code must compile against the C0 HAL. Reference shape:

```c
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef osc = {0};
  RCC_ClkInitTypeDef clk = {0};
  osc.OscillatorType      = RCC_OSCILLATORTYPE_HSI;
  osc.HSIState            = RCC_HSI_ON;
  osc.HSIDiv              = RCC_HSI_DIV1;              /* HSI48 / 1 */
  osc.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  if (HAL_RCC_OscConfig(&osc) != HAL_OK) Error_Handler();
  clk.ClockType      = RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_PCLK1;
  clk.SYSCLKSource   = RCC_SYSCLKSOURCE_HSI;
  clk.SYSCLKDivider  = RCC_SYSCLK_DIV1;               /* verify name in C0 HAL */
  clk.AHBCLKDivider  = RCC_HCLK_DIV1;                 /* verify name in C0 HAL */
  clk.APB1CLKDivider = RCC_APB1_DIV1;                 /* verify name in C0 HAL */
  if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_1) != HAL_OK) Error_Handler();
}
```

### FW-02: No hard-coded 64 MHz (risk 2)

- Delete `TIM16_INPUT_CLOCK_HZ`. Compute the timer clock at runtime: `HAL_RCC_GetPCLK1Freq()`, ×2 if the APB prescaler is not 1.
- TIM14 is initialised but never started. Delete `MX_TIM14_Init`, or fix its prescaler to `clk/1000 − 1`.

### FW-03: SPI ÷4 and 16-bit frames (risk 3)

- `BaudRatePrescaler = SPI_BAUDRATEPRESCALER_4`, giving **12 MHz ≤ the MCP4901's 20 MHz maximum**.
- `DataSize = SPI_DATASIZE_16BIT`. Keep the current CPOL/CPHA (MCP4901 mode 0,0).
- Enable the SPI once at init with `__HAL_SPI_ENABLE`.

### FW-04: Fast sample ISR, no HAL in the hot path (risk 4)

Replace the `HAL_TIM_PeriodElapsedCallback` path with a direct `TIM16_IRQHandler` in `stm32c0xx_it.c`. Give it the highest NVIC priority. Target: < 2.5 µs per sample at 48 MHz, measured in VER-08.

```c
void TIM16_IRQHandler(void)
{
  TIM16->SR = ~TIM_SR_UIF;                                   /* clear update flag */
  const uint8_t idx = (uint8_t)(phase_accumulator >> 24);
  phase_accumulator += phase_increment;
  const uint16_t frame = (uint16_t)(0x3000u | ((uint16_t)active_wave_table[idx] << 4));
  GPIOB->BRR = GPIO_PIN_0;                                   /* CS low */
  *(__IO uint16_t *)&SPI1->DR = frame;                       /* one 16-bit frame */
  while ((SPI1->SR & SPI_SR_TXE) == 0u) { }
  while ((SPI1->SR & SPI_SR_BSY) != 0u) { }
  GPIOB->BSRR = GPIO_PIN_0;                                  /* CS high -> DAC latches (LDAC=GND) */
  while ((SPI1->SR & SPI_SR_RXNE) != 0u) { (void)*(__IO uint16_t *)&SPI1->DR; } /* drain RX */
}
```

Also:
- Enable auto-reload preload (`TIM16->CR1 |= TIM_CR1_ARPE`).
- Keep `active_wave_table` swaps atomic, as now.

### FW-05: Phase-continuous frequency changes (risk 17)

In `GeneratorFrequency_Update()`:
- **Don't** zero `phase_accumulator`, and **don't** reset the TIM16 counter.
- Compute ticks from the runtime clock. Write `TIM16->ARR = ticks − 1`; with preload, it takes effect at the next update.
- Update `phase_increment`, computed from the *actual* sample rate `clk/ticks`, inside a short critical section.

### FW-06: Button state machine (risk 10)

Replace the falling-edge interrupt flags with polling:
- Configure PA8/PA9 as inputs with pull-up; no EXTI.
- Call this every main-loop pass, at least once per millisecond:

```c
typedef enum { BTN_UP, BTN_DOWN_PENDING, BTN_DOWN, BTN_UP_PENDING } BtnState;
typedef struct { GPIO_TypeDef *port; uint16_t pin; BtnState st; uint32_t t; } Button;
#define BTN_PRESS_MS    5U    /* must read low continuously this long */
#define BTN_RELEASE_MS 30U    /* must read high continuously this long before re-arming */

static bool Button_Pressed(Button *b, uint32_t now)
{
  const bool low = (HAL_GPIO_ReadPin(b->port, b->pin) == GPIO_PIN_RESET);
  switch (b->st) {
    case BTN_UP:           if (low) { b->st = BTN_DOWN_PENDING; b->t = now; } break;
    case BTN_DOWN_PENDING: if (!low) { b->st = BTN_UP; }
                           else if ((now - b->t) >= BTN_PRESS_MS) { b->st = BTN_DOWN; return true; }
                           break;
    case BTN_DOWN:         if (!low) { b->st = BTN_UP_PENDING; b->t = now; } break;
    case BTN_UP_PENDING:   if (low) { b->st = BTN_DOWN; }
                           else if ((now - b->t) >= BTN_RELEASE_MS) { b->st = BTN_UP; }
                           break;
  }
  return false;
}
```

A press counts once. A new press needs the button to have been released for 30 ms, so release bounce can never count.

### FW-07: Pot "pickup" on mode change (risk 16)

On a mode change, **don't** apply the pot immediately (remove `previous_adc = 0xFFFF`):
- Compute the ADC position that corresponds to the current value:
  - frequency: `adc = 4095 · ln(f) / ln(fmax)`
  - amplitude: `adc = a · 4095 / AMP_MAX`
- Ignore the pot until it comes within ±64 counts of that position, **or** crosses it (track the sign of `adc − target`).
- Optionally blink the new mode's LED at 4 Hz until pickup.

### FW-08: Amplitude limit (risk 15)

Set `DAC_MAX_AMPLITUDE` to **124**, giving DAC codes 4…252 (≤ VDD − 0.04 V of the DAC's swing). Under G1-B use **116**. Scale the pot mapping to the new maximum.

### FW-09: Frequency limits (risks 6, 7)

- `MAX_ANALOG_FREQUENCY_HZ = 20000`: 10 samples/cycle at 200 kS/s; with HW-08 the images are ≤ −28 dBc.
- `MAX_SQUARE_FREQUENCY_HZ = 20000`: the DAC slews at 0.55 V/µs, so edges are about 6 µs. Document "square edges ≈ 6 µs; best below about 10 kHz".
- Keep the 1 Hz minimum.

### FW-10: Remove template leftovers (risk 28)

- Delete `MX_USART2_UART_Init` and its handle, the `T_NRST_Pin` interrupt setup, and `LD3_Pin`.
- Make sure no other code touches PA2, PA3, PF2 or PA14.

### FW-11: Safe start-up and glitch-free path switching (risk 12)

- **GPIO init levels:** PB0 high (CS idle), **PB9 high**, PB5 low; LEDs per the defaults. Remove the blanket `HAL_GPIO_WritePin(..., RESET)` that briefly drives PB9 and PB0 low.
- **Before starting TIM16:** write DAC mid-scale (code 128), then `OutputRouting_Update()`, then the LEDs, then start TIM16.
- **`OutputRouting_Update()` must be "make before break":** turn on the **new** mute MOSFET before releasing the old one.
  - Square: set PB9 high, then clear PB5.
  - Sine/triangle: set PB5 high, then clear PB9.
  - Never leave both low. (Both high for a few µs is acceptable.)

**Firmware [VERIFY].**
- Builds with 0 errors and 0 new warnings at `-Wall -Wextra`.
- Flash size and RAM usage reported.
- A static check that no HAL call remains in `TIM16_IRQHandler`.

---

## 7. Documentation fixes

- **DOC-01, README.**
  - **Specifications:** 1 Hz–20 kHz for all waveforms; 0–3.0 Vpp into ≥ 10 kΩ (G1-A) or the G1-B figures; square edges about 6 µs (DAC-slew limited); frequency accuracy about ±1% (internal oscillator); output AC-coupled with about 10 s DC settling after power-up (R9·C2); at power-off the output dips about −1.5 V and recovers.
  - **Results table:** replace the Rev A "Results" table (12/14 ns edges, 0.72% THD, ±1.2%) with "Rev B — to be measured". Rev A firmware couldn't run on the C031 as shipped, so those figures can't stand.
  - **Protection wording:** say what exists (polyfuse, VBUS TVS, output TVS); remove "robust power protection".
  - **Programming section:** update to the FW-00 project.
- **DOC-02:** finish `Hardware/RevB/CHANGELOG.md`. Bump the title block and silk to Rev B.
- **DOC-03, Manufacturing section.**
  - Pre-order notes: U1 C5456169 and J2 (or the new connector) may need pre-ordering into the JLCPCB parts library.
  - Through-hole parts: J1, J3, SW1–SW3, and RV1 if PTV09.
  - The polarized/rotation checklist for VER-06.

---

## 8. Verification and release package

- **VER-01, ERC/DRC/parity.** ERC 0 errors; DRC 0 errors, 0 unconnected, 0 schematic-parity issues; the three old exclusions are gone. Diff the netlist against the baseline and check **every** change against Appendix F. Unexpected differences fail the check.
- **VER-02, BOM (JLCPCB format).** Columns `Comment,Designator,Footprint,LCSC Part #,Quantity`, grouped by identical value, footprint and LCSC.
  - Exclude TP1–TP4, mounting holes and fiducials.
  - Check every LCSC number against MPN, package, value and rating, and record stock and Basic/Extended status.
  - The changes are summarised in Appendix E.
- **VER-03, CPL (JLCPCB format).** Columns `Designator,Mid X,Mid Y,Layer,Rotation`, using the **same origin convention as Rev A** (absolute coordinates, Y negated, as in the existing CPL).
  - Every assembled designator appears exactly once.
  - Rotations are listed for the polarized and oriented parts: U1, U2, U4, U5, Q3, Q4, D1–D7, C8, J2/USB-C, RV1, F1.
- **VER-04, Gerbers and drill.** Export with the board's saved plot parameters: F/B Cu, Mask, Silk, Paste, Edge.Cuts; PTH and NPTH Excellon in mm.
  - Zip them as `Manufacturing/JLCPCB/Waveform_Generator_RevB_Gerbers.zip`.
  - Render every layer to PNG (gerbv or KiCad export). Inspect for: the outline closed; no silk on pads; the new top pour present; via count and holes consistent with the drill file (NPTH non-empty if G4 adds holes).
- **VER-05, Documentation exports.** Updated schematic PDF, layout image, 3D render, and the Manufacturing/Assembly position file.
- **VER-06, [HUMAN] JLCPCB preview checklist.** The user uploads to JLCPCB without paying, then checks rotation and polarity in the placement preview for every item in the VER-03 list. Record the outcome.
- **VER-07, [HUMAN] option bytes,** on the first board. Read them with STM32CubeProgrammer (`-ob displ`) and record **NRST_MODE** (must be reset I/O) and **nBOOT_SEL/nBOOT0**. Don't change them.
- **VER-08:** bring-up test plan (Appendix G), handed to the user for after assembly.

---

## 9. Final report (deliver to the user)

1. **Gate decisions** taken.
2. **A table of every fix ID:** status (Done / Partial / Human pending / Skipped), files changed, verification evidence (report filenames, measured distances, netlist lines).
3. **ERC/DRC summary** before vs after, plus a list of the remaining warnings with their justifications.
4. **BOM delta** with LCSC numbers, stock, Basic/Extended and approximate cost change.
5. **Open risks** that are accepted rather than fixed. At minimum:
   - Single-pole filter limits.
   - AC-coupled output settling.
   - Internal-oscillator accuracy.
   - Anything skipped at a gate.
6. **Exact JLCPCB upload steps** and the VER-06 checklist.

---

## Appendix A: Rev A footprint table (KiCad absolute mm; board top-left = (131.45, 79.05))

| Ref | Value | Footprint | X (mm, KiCad abs) | Y (mm, KiCad abs) | Rot | From left / top edge (mm) | LCSC |
|---|---|---|---|---|---|---|---|
| C1 | 2.2n | C_0805_2012Metric | 146.200 | 94.525 | 90 | 14.8 / 15.5 | C28260 |
| C2 | 10u | C_1206_3216Metric | 168.075 | 99.750 | 180 | 36.6 / 20.7 | C9807 |
| C3 | 100n | C_0805_2012Metric | 171.050 | 110.300 | 90 | 39.6 / 31.2 | C49678 |
| C4 | 100n | C_0805_2012Metric | 170.800 | 93.850 | -90 | 39.4 / 14.8 | C49678 |
| C5 | 100n | C_0805_2012Metric | 145.500 | 107.900 | 90 | 14.1 / 28.9 | C49678 |
| C6 | 10u | C_0805_2012Metric | 143.300 | 107.900 | 90 | 11.9 / 28.9 | C15850 |
| C7 | 10u | CP_EIA-3216-18_Kemet-A | 146.898 | 115.950 | 0 | 15.4 / 36.9 | C7171 |
| C8 | 10u | CP_EIA-3216-18_Kemet-A | 137.700 | 115.950 | 180 | 6.2 / 36.9 | C7171 |
| C9 | 100n | C_0805_2012Metric | 159.350 | 120.275 | 180 | 27.9 / 41.2 | C49678 |
| C10 | 100n | C_0805_2012Metric | 134.100 | 114.950 | -90 | 2.7 / 35.9 | C49678 |
| C11 | 100nF | C_0805_2012Metric | 141.150 | 98.725 | 0 | 9.7 / 19.7 | C49678 |
| D1 | LED_Red | LED_0805_2012Metric | 167.613 | 104.700 | 180 | 36.2 / 25.7 | C84256 |
| D2 | LED_Red | LED_0805_2012Metric | 167.613 | 109.300 | 180 | 36.2 / 30.2 | C84256 |
| D3 | LED_Red | LED_0805_2012Metric | 167.650 | 107.000 | 180 | 36.2 / 28.0 | C84256 |
| D4 | LED_Red | LED_0805_2012Metric | 153.637 | 119.425 | 90 | 22.2 / 40.4 | C84256 |
| D5 | LED_Red | LED_0805_2012Metric | 156.150 | 119.487 | 90 | 24.7 / 40.4 | C84256 |
| J1 | Conn_01x05 | PinHeader_1x05_P2.54mm_Horizontal | 171.040 | 83.700 | 90 | 39.6 / 4.7 | C492413 |
| J2 | USB_B_Micro | USB_Micro-B_Amphenol_10104110_Horizontal | 138.100 | 123.700 | 0 | 6.7 / 44.7 | C2931352 |
| J3 | Conn_01x02 | JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical | 179.100 | 97.700 | -90 | 47.7 / 18.7 | C158012 |
| Q3 | IRLML0030 | SOT-23 | 149.537 | 90.625 | 180 | 18.1 / 11.6 | C67272 |
| Q4 | IRLML0030 | SOT-23 | 150.400 | 96.725 | 90 | 19.0 / 17.7 | C67272 |
| R1 | 560 | R_0805_2012Metric | 144.100 | 94.513 | 90 | 12.7 / 15.5 | C28636 |
| R2 | 4k7 | R_0805_2012Metric | 146.200 | 90.812 | 90 | 14.8 / 11.8 | C17673 |
| R3 | 6.8k | R_0805_2012Metric | 142.000 | 94.525 | -90 | 10.6 / 15.5 | C17772 |
| R4 | 4k7 | R_0805_2012Metric | 142.000 | 90.912 | -90 | 10.6 / 11.9 | C17673 |
| R5 | 10k | R_0805_2012Metric | 175.350 | 119.912 | -90 | 43.9 / 40.9 | C17414 |
| R6 | 220 | R_0805_2012Metric | 154.537 | 116.175 | 180 | 23.1 / 37.1 | C17557 |
| R7 | 10k | R_0805_2012Metric | 143.800 | 102.237 | -90 | 12.4 / 23.2 | C17414 |
| R8 | 5k6 | R_0805_2012Metric | 147.500 | 102.237 | 90 | 16.1 / 23.2 | C4382 |
| R9 | 1M | R_0805_2012Metric | 174.000 | 98.800 | 90 | 42.6 / 19.8 | C17514 |
| R10 | 220 | R_0805_2012Metric | 158.800 | 115.037 | -90 | 27.4 / 36.0 | C17557 |
| R11 | 10k | R_0805_2012Metric | 171.050 | 113.963 | 90 | 39.6 / 34.9 | C17414 |
| R12 | 220 | R_0805_2012Metric | 163.438 | 104.700 | 0 | 32.0 / 25.7 | C17557 |
| R13 | 220 | R_0805_2012Metric | 163.463 | 109.400 | 0 | 32.0 / 30.4 | C17557 |
| R14 | 220 | R_0805_2012Metric | 163.463 | 107.100 | 0 | 32.0 / 28.0 | C17557 |
| R15 | 49.9 | R_0805_2012Metric | 162.400 | 98.200 | 180 | 31.0 / 19.2 | C17720 |
| RV1 | 10k | Potentiometer_Bourns_TC33X_Vertical | 179.350 | 116.150 | 0 | 47.9 / 37.1 | C719176 |
| SW1 | SIGNAL_SW | SW_PUSH_6mm | 173.800 | 106.700 | 0 | 42.4 / 27.7 | C93157 |
| SW2 | RESET_SW | SW_PUSH_6mm | 174.000 | 88.400 | 0 | 42.6 / 9.4 | C93157 |
| SW3 | SETTINGS_SW | SW_PUSH_6mm | 171.950 | 122.650 | 180 | 40.5 / 43.6 | C93157 |
| TH1 | 250mA | Fuse_1206_3216Metric | 140.500 | 118.600 | 0 | 9.1 / 39.5 | C99561 |
| TP1 | GND | TestPoint_THTPad_D2.5mm_Drill1.2mm | 133.950 | 81.150 | 0 | 2.5 / 2.1 | — (not assembled) |
| TP2 | DAC | TestPoint_THTPad_D2.5mm_Drill1.2mm | 138.950 | 81.150 | 0 | 7.5 / 2.1 | — (not assembled) |
| TP3 | SINE | TestPoint_THTPad_D2.5mm_Drill1.2mm | 144.150 | 81.150 | 0 | 12.7 / 2.1 | — (not assembled) |
| TP4 | SQUARE | TestPoint_THTPad_D2.5mm_Drill1.2mm | 149.450 | 81.150 | 0 | 18.0 / 2.1 | — (not assembled) |
| U1 | STM32C031K6Tx | LQFP-32_7x7mm_P0.8mm | 152.600 | 109.225 | 0 | 21.2 / 30.2 | C5456169 |
| U2 | MCP4901 | SOIC-8_3.9x4.9mm_P1.27mm | 135.995 | 106.775 | 90 | 4.5 / 27.7 | C623655 |
| U4 | LM1117IMP-3.3/NOPB | SOT-223-3_TabPin2 | 148.700 | 122.000 | -90 | 17.2 / 43.0 | C129334 |
| U5 | TLV2372 | SOIC-8_3.9x4.9mm_P1.27mm | 135.915 | 95.775 | -90 | 4.5 / 16.7 | C27204 |

## Appendix B: Rev A pin maps (pad = net @ absolute position)

- **U1** (STM32C031K6Tx): 1=PB9@(148.42,106.42); 2=NC@(148.42,107.22); 3=NC@(148.42,108.02); 4=+3.3V@(148.42,108.82); 5=GND@(148.42,109.62); 6=PF2@(148.42,110.42); 7=PA0@(148.42,111.22); 8=NC@(148.42,112.02); 9=NC@(149.80,113.40); 10=NC@(150.60,113.40); 11=NC@(151.40,113.40); 12=NC@(152.20,113.40); 13=NC@(153.00,113.40); 14=SPI1_MOSI@(153.80,113.40); 15=PB0@(154.60,113.40); 16=PB1@(155.40,113.40); 17=PB2@(156.78,112.02); 18=PA8@(156.78,111.22); 19=PA9@(156.78,110.42); 20=NC@(156.78,109.62); 21=NC@(156.78,108.82); 22=NC@(156.78,108.02); 23=NC@(156.78,107.22); 24=SYS_SWDIO@(156.78,106.42); 25=SYS_SWCLK@(155.40,105.05); 26=NC@(154.60,105.05); 27=SPI1_SCK@(153.80,105.05); 28=PB4@(153.00,105.05); 29=PB5@(152.20,105.05); 30=PB6@(151.40,105.05); 31=PB7@(150.60,105.05); 32=NC@(149.80,105.05)
- **U2** (MCP4901): 1=+3.3V@(134.09,109.25); 2=PB0@(135.36,109.25); 3=SPI1_SCK@(136.63,109.25); 4=SPI1_MOSI@(137.90,109.25); 5=GND@(137.90,104.30); 6=+3.3V@(136.63,104.30); 7=GND@(135.36,104.30); 8=DAC@(134.09,104.30)
- **U4** (LM1117IMP-3.3/NOPB): 1=GND@(151.00,118.85); 2=+3.3V@(148.70,118.85); 2=+3.3V@(148.70,125.15); 3=+5V@(146.40,118.85)
- **U5** (TLV2372): 1=Net-(U5A--)@(137.82,93.30); 2=Net-(U5A--)@(136.55,93.30); 3=DAC@(135.28,93.30); 4=GND@(134.01,93.30); 5=Net-(U5B-+)@(134.01,98.25); 6=Net-(U5B--)@(135.28,98.25); 7=Net-(R15-Pad2)@(136.55,98.25); 8=+5V@(137.82,98.25)
- **Q3** (IRLML0030): 1=PB5@(150.47,91.58); 2=GND@(150.47,89.67); 3=SQUARE@(148.60,90.62)
- **Q4** (IRLML0030): 1=PB9@(149.45,97.66); 2=GND@(151.35,97.66); 3=SIN/TRI@(150.40,95.79)
- **J1** (Conn_01x05): 1=PF2@(171.04,83.70); 2=GND@(173.58,83.70); 3=SYS_SWCLK@(176.12,83.70); 4=SYS_SWDIO@(178.66,83.70); 5=+3.3V@(181.20,83.70)
- **J2** (USB_B_Micro): 1=Net-(J2-VBUS)@(136.80,122.15); 2=NC@(137.45,122.15); 3=NC@(138.10,122.15); 4=NC@(138.75,122.15); 5=GND@(139.40,122.15); SH=GND@(134.35,125.00); SH=GND@(136.95,125.00); SH=GND@(139.25,125.00); SH=GND@(141.85,125.00)
- **J3** (Conn_01x02): 1=GND@(179.10,97.70); 2=Net-(J3-Pin_2)@(179.10,100.20)
- **RV1** (10k): 1=+3.3V@(177.55,115.15); 2=PA0@(180.80,116.15); 3=GND@(177.55,117.15)

## Appendix C: Rev A bottom-layer (B.Cu) signal routing (total length per net)

| Net | Width | Length on B.Cu | HW-16 action |
|---|---|---|---|
| PF2 (NRST) | 0.3 | 21.9 mm | shorten / move to F.Cu where possible |
| SPI1_SCK | 0.3 | 19.0 mm | **move to F.Cu**, or one hop ≤ 5 mm away from the analog area |
| Net-(R15-Pad2) (U5B out) | 0.5 | 12.6 mm | prefer F.Cu |
| PA0 (pot wiper) | 0.3 | 11.8 mm | shorten |
| +5V | 0.5 | 11.3 mm | keep; stitch both sides |
| SPI1_MOSI | 0.3 | 10.5 mm | shorten; keep away from the analog area |
| PB6 (LED) | 0.3 | 9.4 mm | low priority |
| Net-(U5B--) (U5B inverting input) | 0.3 | 7.9 mm | **must move to F.Cu, ≤ 5 mm total** |
| PB7 (LED) | 0.3 | 7.0 mm | low priority |
| PB4 (LED) | 0.3 | 6.0 mm | low priority |
| SIN/TRI | 0.3 | 5.7 mm | the segment at x 139.85 (y 89.95–95.45) cuts the U5 return; move it |
| PB0 (DAC CS) | 0.3 | 3.1 mm | OK |

## Appendix D: Traceability (Rev A risk # → fix IDs)

| # | Risk | Fix |
|---|---|---|
| 1 | Clock config is for STM32G0; won't build | FW-01 |
| 2 | 64 MHz constants | FW-02 |
| 3 | SPI 24 MHz > 20 MHz | FW-03 |
| 4 | ISR can't sustain 200 kS/s | FW-04 |
| 5 | Can't drive 50 Ω | G1 → HW-11, DOC-01 |
| 6 | 100 kHz square is a triangle | FW-09, DOC-01 |
| 7 | High-frequency sine/triangle quality | HW-08, FW-09 |
| 8 | RV1 trimmer wear-out | G2 → HW-12 |
| 9 | Switch wetting current | HW-05, HW-06 (G5) |
| 10 | Release-bounce double counts | HW-05, FW-06 |
| 11 | LM1117 stability | HW-01 |
| 12 | Floating MOSFET gates / both-off gain step | HW-04, FW-11 |
| 13 | 10 s settling; sine↔square DC step | HW-07 (step removed), G1, DOC-01 |
| 14 | Path gain and amplitude mismatch | HW-07 |
| 15 | DAC top-code clipping | FW-08 |
| 16 | Pot jump on mode change | FW-07 |
| 17 | Phase reset on frequency change | FW-05 |
| 18 | No J3 protection | HW-10 |
| 19 | No VBUS TVS | HW-02 |
| 20 | Micro-USB mechanical | G3 → HW-13 |
| 21 | Long decoupling loops | HW-14 |
| 22 | NRST capacitor far from pin | HW-15 |
| 23 | Bottom-layer traces slice the ground | HW-16 |
| 24 | U5B inverting-input trace | HW-09, HW-16 |
| 25 | Dropout on weak USB | HW-01 |
| 26 | Tantalum short failure | HW-01 (C7 ceramic); F1 remains |
| 27 | USB attach capacitance | HW-03 |
| 28 | Firmware template leftovers | FW-10 |
| 29 | PA14/BOOT0 option bytes | VER-07, DOC-01 |
| 30 | Frequency accuracy ±1% | DOC-01 |
| 31 | Footprint-update traps | HW-18 |
| 32 | Polarity not shown in schematic | HW-03, HW-22 |
| 33 | LED labels, order, brightness | HW-19, HW-20 (G6) |
| 34 | No mounting holes or fiducials | G4 → HW-21 |
| 35 | Clearance at the 0.20 mm limit | HW-23 |
| 36 | Power-off negative swing; C2 leakage offset | DOC-01 |
| 37 | README overstatements, empty fields, TH prefix | DOC-01, HW-18, HW-22 |
| — | 0.2 mm sole +3.3V feed | HW-17 |

## Appendix E: BOM delta (Rev A → Rev B, before gate-specific items)

**Value and part changes:**

| Designator | Rev A | Rev B | LCSC |
|---|---|---|---|
| U4 | LM1117IMP-3.3 (C129334) | **LDL1117S33R** | **C435835** |
| C7 | 10 µF 16 V tantalum A (C7171) | **10 µF 25 V X5R 1206** | **C9807** (merges with C2) |
| C8 | 10 µF 16 V tantalum A (C7171) | **4.7 µF 16 V tantalum A** | **C7187** |
| C1 | 2.2 nF C0G | **4.7 nF C0G 0805 50 V ±5%** | look up (Basic preferred) |
| C3, C9 | 100 nF | **330 nF X7R 0805** | look up |
| C4 | 100 nF | **10 nF X7R 0805** | look up |
| R2 | 4.7 kΩ | **5.9 kΩ 1% 0805** | look up |
| R7 | 10 kΩ | **7.87 kΩ 1% 0805** | look up |
| R5, R11 | 10 kΩ | **2.7 kΩ 1% 0805** | look up |
| R6, R10, R12–R14 (G6-A) | 220 Ω | **1 kΩ 1% 0805** | look up |
| TH1 → F1 | 1206L025YR | unchanged part | C99561 |

**New parts:**

| Designator | Part | LCSC |
|---|---|---|
| R16, R17 | 100 kΩ 1% 0805 | look up |
| R18, R19 | 330 Ω 1% 0805 | look up |
| R20 (G5-A) | 2.7 kΩ | look up |
| C12, C13 | 100 nF X7R 0402 | look up |
| C14 | 10 pF C0G 0805 | look up |
| D6 | SMF5.0A (or SMF6.0A) | C669056 (alt. C3035812 / C1509112) |
| D7 | SMF5.0CA | C364279 (alt. C914432) |

**Gate-specific:**

| Gate | Part | LCSC |
|---|---|---|
| G1-B | AD8532AR | C147941 |
| G1-B | 470 µF capacitor | look up |
| G1-B | R9 → 10 kΩ | look up |
| G2-A | RV1 PTV09A-4020F-B103 | C5848782 |
| G3-B/C | Connector | look up |
| G3-C | R21/R22 5.1 kΩ | look up |
| G4 | Holes, fiducials | not assembled |

**Lines that may drop out:**
- 220 Ω (C17557) if G6-A.
- 10 kΩ (C17414) if no 10 kΩ remains.
- 4.7 kΩ (C17673) remains for R4 only.

## Appendix F: Expected Rev B netlist changes (for the VER-01 diff)

**Added:**

| Connection | Parts and pins |
|---|---|
| `PB5` | + R16.1 |
| `GND` | + R16.2, D6.A, D7.(GND pin), C12.(GND), C13.(GND), [R21.2, R22.2 under G3-C] |
| `PB9` | + R17.1 |
| `+3.3V` | + R17.2, [R20.2 under G5-A] |
| `PA9` | {U1.19, R11, C3, R18.1}. **SW1 is no longer on PA9.** |
| `SW1_RAW` (new) | {SW1.2, SW1.2, R18.2} |
| `PA8` | {U1.18, R5, C9, R19.1}. **SW3 is no longer on PA8.** |
| `SW3_RAW` (new) | {SW3.2, SW3.2, R19.2} |
| `PF2` | + C13.1, [R20.1 under G5-A] |
| `VBUS` (renamed from Net-(J2-VBUS)) | {J2 VBUS pin(s), F1 input pad, D6.K} |
| `OUT` (renamed from Net-(J3-Pin_2)) | {C2.1, J3.2, R9.1, D7.(signal pin)} |
| `U5B_INV` (recommended label) | {U5.6, R7, R8, C14} |
| `U5B_OUT` (recommended label) | {U5.7, R7, R15, C14} |
| C12 | between +3.3V (U2.6 side) and GND (U2.7 side). The topology is the same nets as Rev A; placement is checked in HW-14. |

**Renamed:**
- TH1 → F1.
- D2 ↔ D3, and R13 ↔ R14 (designators only; pin-to-net unchanged).

**Unchanged:** all other connections. **Any other difference fails VER-01.**

## Appendix G: Bring-up test plan (after assembly; hand to the user)

1. **Visual:** tantalum C8 orientation, U4 type, D6 and D7 present, no solder bridges at U1 or J2.
2. **First power:** current-limited 5 V supply at 100 mA instead of USB. Idle current with blank flash should be a few mA. +5V ≈ 4.9–5.0 V, +3.3V = 3.30 ± 0.07 V.
3. **3.3 V stability:** scope +3.3V, AC-coupled, at 20 mV/div. No oscillation; noise < 10 mVpp.
4. **Flash and option bytes:** read the option bytes (VER-07) and flash the FW-00 build.
5. **Sample clock:** scope PB0 (CS). At 1 kHz sine, CS pulses at 200 kHz with no missing pulses; the ISR (CS low plus overhead) is < 2.5 µs.
6. **Output, unloaded, with a 1 MΩ scope:**
   - Sine 1 kHz ≈ 3.00 Vpp; square 1 kHz ≈ 3.00 Vpp.
   - The DC level settles to 0 V within about 30 s of power-up.
   - No DC step when switching sine ↔ square.
7. **Frequency sweep:** 1 Hz, 10 Hz, 1 kHz, 10 kHz and 20 kHz within ±2%. Images at 20 kHz ≤ −25 dBc (FFT).
8. **Buttons:**
   - 100 short presses and 20 long holds (> 1 s) per button, with zero double steps.
   - After a mode change, the pot has no effect until it reaches the current value (pickup).
9. **Reset:** SW2 resets reliably. Holding reset doesn't move the output DC level (Q4 pull-up working).
10. **Load test, G1-A:** 10 kΩ load → amplitude within 1%. Under G1-B: 50 Ω load → ≈ 1.5 Vpp with no clipping at 1 kHz; 10 Hz square tilt < 5%.
11. **ESD sanity (optional):** touch J3 and the USB shell with a grounded wrist strap removed; no resets.

## Appendix H: Corrections to earlier review advice (already reflected above)

1. **LDO fix.** Increasing C7 to 22–47 µF tantalum does **not** restore LM1117 stability margin, because the parallel ceramics still dominate near the loop crossover. The fix is the ceramic-stable LDL1117 (HW-01). If the LM1117 must stay, the fallback is about 1 Ω (0.5–2 Ω) in series between C7 and the C5/C6/C10 cluster. That costs about 20–30 mV of DAC reference.
2. **Amplitude.** R7 = 6.8 kΩ or R8 = 8.2 kΩ gives about 2.8 Vpp, not 3.0. Use R7 = 7.87 kΩ with the 124-code limit (HW-07, FW-08).
3. **Footprint updates.** Updating TH1, R7 or C9 from the library without adding 180° would short pads (HW-18).
4. **Gate resistors.** Pull-downs on *both* gates would leave both paths un-muted during reset, which doubles the effective gain and steps the DC level. Exactly one path must be muted, hence R17 to +3.3V on Q4 (HW-04).
