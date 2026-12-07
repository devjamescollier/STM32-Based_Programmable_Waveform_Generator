# Rev B final report (REV_B_FIX_PLAN.md §9)

Branch `rev-b`, 2026-12-06. Detail and evidence for every item: [`CHANGELOG.md`](CHANGELOG.md).
Part data: local JLCPCB catalog snapshot dated **2026-10-27**. It is not live stock: recheck before ordering.

## 1. Gate decisions

| Gate | Decision |
|---|---|
| G1 Output load | **A**: high-impedance output (≥ 10 kΩ). TLV2372, C2 10 µF and R9 1 MΩ kept. No 50 Ω drive. |
| G2 Front-panel pot | **A**: Bourns PTV09A. The plan's C5848782 is absent from the catalog, so the user approved **PTV09A-4025F-B103, C7262626** (25 mm shaft). |
| G3 USB connector | **C**: USB-C. The user approved **HRO TYPE-C-31-M-12, C165948**. CC pull-downs R21/R22 5.1 kΩ. |
| G4 Mounting holes | **B**: outline +5 mm left and right (62 × 48 mm), **4 × M3 NPTH at irregular positions** (user choice; corners blocked). |
| G5 Reset pull-up | **A**: R20 2.7 kΩ PF2 → +3.3V. |
| G6 LED current | **A**: LED resistors 1 kΩ. |
| Other | D6 = **SMF6.0A** (C123790). The 11 Rev A `silk_edge_clearance` exclusions were kept and justified; 9 remain (J1), and the 2 for J2 disappeared with the micro-B. The LCSC numbers from the Rev A BOM were copied into the schematic. The user chose the full rework of the HW-16 inverting-input node, and the West-side routing was done by coordinates. |

## 2. Fix status

Status: **Done**, **Partial** (done, but a plan target was not fully met), or **Human pending** (implemented; a [HUMAN] check remains). Nothing was skipped.

| ID | Status | Files | Verification evidence |
|---|---|---|---|
| HW-01 | Done | sch, pcb | U4 LDL1117S33R C435835. User datasheet review: stable for C_OUT 1–22 µF; +3.3V has 20.3 µF nominal ceramic, so **don't add more**. Pinout per Table 1 confirms the drop-in. C7 is now a 10 µF 0805 (C15850; HW-24), same nominal value. |
| HW-02 | Partial | sch, pcb | D6 SMF6.0A, cathode on `/VBUS`. Netlist D6.1 = /VBUS, D6.2 = GND. D6 is **≈ 5.6 mm** of trace from J2 VBUS (plan ~3 mm; the USB-C courtyard prevents closer). |
| HW-03 | Done | sch, pcb | C8 4.7 µF tantalum C7187, polarised symbol, + on +5V. +5V capacitance with C15 (HW-24) and C11: 5.8 µF nominal, **6.38 µF** with +10 % tolerance ≤ 10 µF. UUID restored before F8 (`tools/check_uuid_links.py`). |
| HW-04 | Done | sch, pcb | R16 PB5→GND, R17 PB9→+3.3V, both 100 kΩ (C149504). Netlist per Appendix F. |
| HW-05 | Done | sch, pcb | R5/R11 2.7 kΩ, C3/C9 330 nF, R18/R19 330 Ω; nets SW1_RAW/SW3_RAW. Contact 1.15 mA, release τ 0.83 ms. |
| HW-06 | Done | sch, pcb | R20 2.7 kΩ at (184.0, 90.6), 3.5 mm B.Cu hop to SW2 (justified). |
| HW-07 | Done | sch | R2 5.9 kΩ, R7 7.87 kΩ: sine 2.997 Vpp, square 3.005 Vpp unloaded; path match 0.28 %. |
| HW-08 | Done | sch | C1 4.7 nF C0G: fc 63.4 kHz, −0.41 dB at 20 kHz, 180 kHz image −28.2 dBc. |
| HW-09 | Done | sch, pcb | C14 10 pF C0G across R7 (pole 2.02 MHz). |
| HW-10 | Human pending | sch, pcb | D7 SMF5.0CA on `/OUT`. **[HUMAN]** leakage is 400 µA max at 5 V per the catalog; check the J3 DC offset and distortion at bring-up. |
| HW-11 | Done | — | G1-A: no change beyond HW-07…10. HPF corner 1.6 Hz into 10 kΩ. |
| HW-12 | Done | sch, pcb, fw | RV1 PTV09A C7262626. **Rotation:** pin 3 is the CW end (datasheet p. 4), so the firmware inverts the averaged ADC value (`ADC_ReadFiltered`): clockwise = increase. **Footprint:** pins, pitch and the 7.0 mm tab line match; tabs 8.8 mm c-c (datasheet's 10.6 mm is outside-to-outside across the 1.8 mm slots), confirmed by LCSC's own footprint (8.6 mm c-c ovals); round Ø2.2 plated holes instead of 1.8 × 2.2 slots (JLCPCB can't plate that slot). RV1 not moved. **Taper: linear**, confirmed by user from distributor listings for the exact part number: RS Components 181-4488 (Electrical Taper = Linear) and Farnell/element14 2519597 (Track Taper = Linear); LCSC lists no taper. MP tabs unconnected (insulated shaft). |
| HW-13 | Done | sch, pcb | J2 USB-C C165948; R21/R22 5.1 kΩ; PWR_FLAG on GND (justified); VBUS pairs joined by a 4.9 mm B.Cu link. |
| HW-14 | Partial | pcb | C12 at U2 VREF/GND, C10 at U2.1, C5/C6 GND vias ≤ 1 mm, U5 pin-4 via at 0.9 mm. U5 → C11 via-to-via **11.9 mm** (target ≤ 6 mm). Pre-order check: no F.Cu path (C11.2 pocket enclosed by U5B_OUT/+5V); return ≈ 14.5 mm via the unbroken B.Cu plane. **Accepted by the user.** |
| HW-15 | Done | sch, pcb | C13 100 nF ≈ 1.2 mm from U1 pin 6; C4 → 10 nF; reset τ 0.30 ms. |
| HW-16 | Partial | pcb | F.Cu GND pour plus 50 stitching vias; U5B_INV moved to F.Cu (B.Cu 7.9 → 0 mm) but is **9.2 mm long** (target ≤ 5 mm); SCK B.Cu 19.0 → 11.7 mm in **two hops** (target one ≤ 5 mm), neither under or beside the analog parts (nearest C14 1.36 mm); pre-order check added 2 flanking GND vias (hop 2 now flanked both sides; hop 1 north only, since U1's pins leave no room to the south); total B.Cu **126.2 → 133.1 mm** (MOSI, PB0 and PF2 longer because of the USB-C entry and R20). `phase4/bcu_report.txt`. |
| HW-17 | Done | pcb | +3.3V feed: U4.2 → C7 0.4 mm, C7 → C5 0.5 mm. |
| HW-18 | Done | sch, pcb | TH1 → F1; +180° on F1/R7/C9, then the library update; 200/200 pads identical; 0 `lib_footprint_mismatch`; the 3 Rev A exclusions removed. |
| HW-19 | Done | sch, pcb | D1/D2/D3 = SIN/TRI/SQR order; 1 kΩ (≈ 1.3 mA); silk labels. |
| HW-20 | Done | pcb | 24 labels ≥ 1.0 mm / 0.15 mm; "Rev B 2026-12"; "≥10kΩ" at J3. 0 silk warnings. |
| HW-21 | Partial | sch, pcb | Outline 62 × 48 mm; H1–H4 M3 NPTH at (129.95, 123.55), (129.95, 87.0), (155.5, 82.55), (184.95, 108.0). **Fiducials not added** (optional; JLCPCB doesn't need them here). |
| HW-22 | Done | sch | LCSC/MPN/datasheet on every assembled symbol; title block Rev B; U5 units B/C fields. |
| HW-23 | Done (report) | — | 18 gaps < 0.25 mm (all ≥ 0.20 per DRC); none trivially nudgeable, so none nudged. `phase4/hw23_gaps_before.txt`. |
| HW-24 | Done | sch, pcb | New (user datasheet review, LDL1117 DS §6.2). C15 1 µF X7R 50 V 0805 (C28323, Basic) at U4 input: **0.92 mm from pin 3**, GND via 0.53 mm. To fit, C7 → 10 µF 0805 (C15850, Basic) between pins 2 and 1; +3.3V feed to C5/U1 via a 4.3 mm B.Cu hop. DRC 0/0/0/0. One F8 incident (stale in-memory schematic), recovered from git; see CHANGELOG. |
| FW-00 | Done | `Software/firmware/` | CMake + arm-none-eabi-gcc 15.3.1, vendored CubeC0 HAL/CMSIS. Build: 0 errors, **0 app warnings** (`-Werror`). |
| FW-01 | Done | main.c | HSI48 ÷1 = 48 MHz, 1 WS set **before** raising SYSCLK (CubeC0 v1.3.1 errata). |
| FW-02 | Done | main.c | Timer clock from `HAL_RCC_GetPCLK1Freq()` (×2 if APB ≠ 1); no TIM14. |
| FW-03 | Done | main.c | SPI ÷4 = 12 MHz, 16-bit, mode 0,0. |
| FW-04 | Done | stm32c0xx_it.c | Register-only ISR at priority 0; `tools/check_isr.sh`: no `HAL_` in the source, **49 instructions, no bl/blx**; vector 0x080009F5. Timing estimate ≈ 2.8–2.9 µs including entry/exit (**VER-08 to measure**). |
| FW-05 | Done | main.c | No phase/counter reset, ARPE, increment from actual clk/ticks. Addition: square wave uses an exact 2³²/n increment, so edges have no jitter (error ≤ 0.041 %). |
| FW-06 | Done | main.c | Polled state machine, 5 ms press / 30 ms release, no EXTI. |
| FW-07 | Done | main.c | Pickup ±64 counts or a crossing; 4 Hz LED blink until pickup. |
| FW-08 | Done | main.c | `DAC_MAX_AMPLITUDE` 124 (codes 4…252). |
| FW-09 | Done | main.c | 1 Hz–20 kHz for all waveforms. |
| FW-10 | Done | — | No USART2/T_NRST/LD3; PA2/PA3/PF2/PA14 untouched. |
| FW-11 | Done | main.c | ODR set before the pins switch to output (PB0 high, PB9 high, PB5 low); start order DAC mid → routing → LEDs → TIM16; make-before-break muting. |
| DOC-01 | Done | README.md | Specs, "Rev B: to be measured", protection wording, programming via FW-00; links checked. |
| DOC-02 | Done | CHANGELOG, pcb, Gerbers | PCB title block A → B (it had been missed); Gerbers re-exported (only revision and timestamps differ); DRC 0/0/0. |
| DOC-03 | Done | README.md | Rev B file table, JLCPCB steps, VER-06 checklist, U1 pre-order, THT parts. |
| VER-01 | Done | `release/` | ERC 0; DRC 0/0/0/0; Appendix F 61 explained / 0 unexplained / 0 missing; refreshed after HW-24: **63 / 0 / 0** (C15 registered as a user-requested addition). |
| VER-02 | Done | RevB BOM | 37 lines / 58 placements (after HW-24), all LCSC numbers verified against MPN and package (`release/ver02_bom_check.md`). |
| VER-03 | Done | RevB CPL | 58 rows (after HW-24), Rev A convention (Y negated), every designator once (`release/ver03_cpl_oriented.txt`). |
| VER-04 | Done | Gerbers, zip | Closed 62.00 × 48.00 outline; NPTH 6. Re-exported under DOC-02 (revision B) after the pre-order check and after HW-24: **PTH 138 = 106 vias + 32 pads**. Regenerated with `tools/release_outputs.sh`. |
| VER-05 | Done | Docs/Images | Schematic PDF/PNG, layout, 3D render, position file. J2/RV1 have no 3D body (no STEP in the KiCad library). |
| VER-06 | Human pending | — | JLCPCB preview checklist (§6 below). |
| VER-07 | Human pending | — | Option bytes on the first board (§6). |
| VER-08 | Human pending | — | Bring-up: plan Appendix G. Includes the ISR-time measurement on PB0. |

**Process deviations:**
- FW-01…FW-11 were written as a single new `main.c`, so they share commit `4df7895` instead of one commit per fix ID. The CHANGELOG has the per-function mapping. Follow-up fixes have their own commits (FW-07 `5ce1659`, FW-00 `2332a8a`).
- HW-06 and HW-10 PCB work shares one board save (logged together).
- HW-21's outline was done in Phase 3 because placement depended on it.

## 3. ERC / DRC, before vs after

| Check | Rev A baseline | Rev B release |
|---|---|---|
| ERC | 0 errors, 0 warnings | **0 errors, 0 warnings** |
| DRC errors | 0 | **0** |
| DRC warnings (not excluded) | 0 | **0** |
| DRC exclusions | 14: 3 `lib_footprint_mismatch` (TH1, R7, C9), 11 `silk_edge_clearance` (J1 ×9, J2 ×2) | **9**: `silk_edge_clearance` on J1 |
| Unconnected | 0 | **0** |
| Schematic parity | 0 | **0** |

The remaining 9 exclusions are justified: J1 is a right-angle header deliberately placed at the board edge. Its footprint silk crosses Edge.Cuts, which the fab clips with no electrical effect.

## 4. BOM delta (snapshot 2026-10-27, prices at 10 boards)

| | Rev A | Rev B |
|---|---|---|
| Lines / Extended lines | 25 / 10 | 37 / 18 |
| Placements | — | 58 |
| Parts cost per board | ≈ USD 3.94 | **≈ USD 5.85** (+1.91; mostly the PTV09A pot at 1.59) |

Excluded: U1 (not in the snapshot) and JLCPCB setup and Extended-part fees (about USD 3 per Extended line per order).

| Ref | Change | LCSC | Type | Stock |
|---|---|---|---|---|
| U4 | LM1117 → LDL1117S33R | C435835 | Ext | 23 017 |
| C7 | tantalum → 10 µF 0805 X5R (HW-24; same part as C6) | C15850 | Basic | 3 710 191 |
| C15 | new 1 µF 50 V X7R 0805, LDL1117 input (HW-24) | C28323 | Basic | 2 117 383 |
| C8 | → 4.7 µF tantalum A | C7187 | Ext | 241 696 |
| D6 | new SMF6.0A | C123790 | Ext | 116 792 |
| D7 | new SMF5.0CA | C364279 | Ext | 131 078 |
| F1 (was TH1) | 1206L025YR | C99561 | Ext | 6 230 |
| J2 | micro-B → USB-C TYPE-C-31-M-12 | C165948 | Ext | 367 975 |
| RV1 | TC33 → PTV09A-4025F-B103 | C7262626 | Ext | **91** |
| R2 / R7 | → 5.9 kΩ / 7.87 kΩ | C17730 / C17810 | Ext | 28 766 / 10 024 |
| C1 | → 4.7 nF C0G | C77063 | Ext | 52 271 |
| C14 | new 10 pF C0G | C157608 | Ext | 111 860 |
| C3, C9 | → 330 nF | C1740 | Preferred | 117 377 |
| C4 | → 10 nF | C1710 | Basic | 1 669 883 |
| C12, C13 | new 100 nF 0402 | C1525 | Basic | 22 560 770 |
| R5, R11, R20 | 2.7 kΩ (R20 new) | C17530 | Basic | 1 784 736 |
| R6, R10, R12–R14 | 220 Ω → 1 kΩ | C17513 | Basic | 44 597 805 |
| R16, R17 | new 100 kΩ | C149504 | Basic | 3 671 721 |
| R18, R19 | new 330 Ω | C17630 | Basic | 1 874 003 |
| R21, R22 | new 5.1 kΩ | C27834 | Basic | 2 881 590 |
| U1 | unchanged | C5456169 | — | **not in snapshot: pre-order** |

## 5. Open risks (accepted, not fixed)

- **Single-pole reconstruction filter:** the 180 kHz image is −28 dBc at a 20 kHz tone. Sine/triangle quality falls off above a few kHz (10 samples/cycle at 20 kHz).
- **AC-coupled output:** ≈ 10 s DC settling after power-up (R9·C2); ≈ −1.5 V dip at power-off.
- **Internal oscillator:** frequency accuracy ≈ ±1 % (HSI48, no crystal).
- **G1-A: no 50 Ω drive.** Into 50 Ω the corner rises to 159 Hz and the swing clips. The silk and README say "≥ 10 kΩ".
- **Square edges ≈ 6 µs** (DAC slew); best below about 10 kHz.
- **Sample ISR ≈ 2.8–2.9 µs (estimate)** against the < 2.5 µs target; ≈ 57 % CPU at 200 kS/s. Measure in VER-08. If it is too slow, move the ISR to RAM or lower the 200 kS/s cap.
- **Layout targets not fully met:** D6 at 5.6 mm, U5B_INV 9.2 mm, SCK two B.Cu hops (hop 1 flanked on its north side only), U5 decoupling return ≈ 14.5 mm through the B.Cu plane (no F.Cu path; accepted by the user), total B.Cu +7 mm; 18 gaps between 0.20 and 0.25 mm.
- **D7 leakage** (400 µA max at 5 V, unspecified at ≤ 1.55 V) may add offset or distortion. Check at bring-up.
- **+3.3V ceramic is near the LDL1117's characterised 22 µF limit** (20.3 µF nominal): don't add capacitance to +3.3V.
- **+3.3V feed to C5/U1** now crosses a 4.3 mm B.Cu hop (HW-24), so the GND plane is cut there; stitching vias are nearby.
- **Supply (live 2026-12-07):** RV1 C7262626 only **19** at LCSC/JLCPCB, accepted as a documented risk with a hand-solder fallback (see §10). U1 is now in JLCPCB stock (908).
- **No fiducials**; J2 and RV1 have no 3D bodies (render only).
- **Unit metadata:** the library update removed KiCad's per-footprint `(units …)` data. It doesn't affect fabrication; one F8 ("Update unit metadata") restores it (optional).
- Nothing was skipped at a gate.

## 6. JLCPCB upload steps and VER-06 checklist

1. Before ordering:
   - Recheck live stock of U1 C5456169, RV1 C7262626 and the Extended parts.
   - Pre-order U1 into your JLCPCB parts library if it isn't in assembly stock.
2. jlcpcb.com → Order now → **Add Gerber file**: `Manufacturing/JLCPCB/Waveform_Generator_RevB_Gerbers.zip`. Check that it detects **2 layers, 62 × 48 mm**. Keep 1.6 mm FR-4 and HASL or ENIG.
3. Turn on **PCB Assembly** → Assemble top side → Confirm.
4. Upload `Waveform_Generator_RevB_JLCPCB_BOM.csv` and `Waveform_Generator_RevB_JLCPCB_CPL.csv` → Process BOM & CPL. Every line should match. TP1–TP4 and H1–H4 aren't in the files.
5. Through-hole lines (J1, J3, SW1–SW3, RV1): accept JLCPCB's THT assembly or deselect them to hand-solder.
6. **Component placements preview (VER-06): don't pay until each row below passes.** Record the result in the CHANGELOG.

| Part | Pass if |
|---|---|
| U1 (LQFP-32) | pin-1 dot on the silk pin-1 mark |
| U2, U5 (SOIC-8) | pin-1 dot/chamfer on the silk pin-1 side |
| U4 (SOT-223) | tab on the large pad |
| Q3, Q4 (SOT-23) | single drain lead on the single-pad side |
| D1–D5 | cathode on the silk cathode mark |
| D6 SMF6.0A | cathode band toward the VBUS side |
| D7 SMF5.0CA | bidirectional: either way is fine |
| C8 tantalum | band (+) on the + mark (+5V) |
| J2 USB-C | opening at the board edge, shell legs in the slots |
| RV1 | pins and tabs in their holes; shaft pointing straight up from the board (3D preview) |
| F1 | on its pads (not polarised) |

If a part is wrong, fix the rotation in the CPL (JLCPCB's preview offset, not the KiCad file) and note it in the CHANGELOG.

7. **VER-07 (first board):**
   - Run `STM32_Programmer_CLI -c port=SWD mode=UR -ob displ`.
   - Record **NRST_MODE** (must be reset input/output) and **nBOOT_SEL / nBOOT0**. Don't change them.
   - Flash `Software/firmware/build/waveform_generator.hex`.
8. **VER-08:** follow plan Appendix G. Step 5 measures the sample ISR on PB0.

## 7. Designators moved from silkscreen to F.Fab, and why

You asked for silkscreen designators wherever they fit. Every F.Fab designator was re-tried at 1.0 mm text against pads, holes, outlines, other designators and the new labels. **J1, SW1 and SW3 went back to silkscreen.** These **13** stay on F.Fab, so they appear in assembly and fab drawings but aren't printed:

| Designator(s) | Why not on silkscreen |
|---|---|
| C5, C12, R7, R22 | Dense analog/power area (U1 west side, U2 VREF, under U5, above the USB-C CC pins). Every candidate spot hits pads, outlines or neighbouring designators. |
| D1, D2, D3, D4, D5 | The only clear spots beside the LEDs carry the functional labels SIN / TRI / SQR / AMP / FREQ (HW-19). |
| SW2 | The space around it holds RESET, R20, C4 and the J1 pin labels. |
| H1 | Mounting hole with no assembly role. Its space holds D6 and the "5V USB" label. |
| C7, R6 | Since HW-24, C7 (now 0805) sits in the pocket between U4, U1, R6 and D4. Neither designator has a clear 1.0 mm spot among the U1 pads, PB0 copper and the D4/D5 text. |

16 other designators were moved on the silkscreen to clear spots (CHANGELOG, Phase 5). Under HW-24, C15 and F1 were also re-placed on the silkscreen.

## 8. Human actions still open

1. Pre-order U1 only if the JLCPCB BOM page shows it short (assembly quantity + 2 spares).
2. Upload the three files (`Manufacturing/JLCPCB/UPLOAD_CHECKLIST.md`; check the SHA-256 values).
3. Check that every BOM line is matched with stock; RV1 short → "do not place" + hand-solder.
4. VER-06 preview checks (cheat sheet in the checklist).
5. Save to cart; send a screenshot of the preview to your reviewer.
6. Pay.
7. After assembly: VER-07 option bytes, then VER-08 bring-up (firmware image in `Hardware/RevB/release/firmware/`).

## 10. Final pre-order pass (2026-12-07): GO

| Step | Result |
|---|---|
| 0 State | pass: KiCad closed; rev-b clean; local = origin = PR head. KiCad's quit-time schematic rewrite committed as HW-24a (formatting only, verified identical) |
| 1 Design checks | pass: ERC 0/0 (project files); DRC 0 errors / 0 warnings / 0 unconnected / 0 parity (9 J1 exclusions); Appendix F + HW-24: 63 explained / 0 unexplained |
| 2 Release = board | pass: BOM, CPL and position file byte-identical; Gerbers, drill and zip identical except dates; all layers; 62.00 × 48.00 mm; PTH 138 (106 + 32); NPTH 6 |
| 3 Rev A trap | done: Rev A JLCPCB files moved to `Manufacturing/JLCPCB/RevA_archive/` |
| 4 BOM / CPL | pass: 37 / 58; both directions match; all Top; no H/TP; MPNs match; unchanged since 896a49a |
| 5 Live stock | pass with **accepted risk: RV1 = 19** (< 50 floor for through-hole parts); hand-solder fallback documented |
| 6 Firmware | pass: clean build, 0 app warnings, FLASH 20 784 B / RAM 2 488 B, ISR check pass; image + SHA-256 in `release/firmware/` |
| 7 Order sheet | done: `UPLOAD_CHECKLIST.md` |
| 8 Tag | `rev-b-order1` on the final commit |

Upload-file SHA-256: Gerbers zip `1545e1dc…c1f4d9`, BOM `8763ff69…51c91eb6f`, CPL `49445cf2…ffedc5e`; firmware hex `a7ea0bf3…72ac6a` (full values in the checklist, `release/firmware/SHA256SUMS` and the tag message).

### Live stock (all 37 lines)
LCSC public product data 2026-12-07 05:09:03Z → 2026-12-07 05:09:31Z; JLCPCB public parts search, same date 05:09:49Z → 05:10:55Z (C17513 retried 05:10:55Z). No login.
Flag rule: stock < 5 boards × qty × 1.2, or < 50 for ICs / through-hole parts.

| # | LCSC | Part | Designators | Qty/board | LCSC stock | JLCPCB stock | JLCPCB library | Flag |
|---|---|---|---|---|---|---|---|---|
| 1 | C77063 | GRM2165C1H472JA01D | C1 | 1 | 14960 | 21173 | Extended |  |
| 2 | C9807 | CL31A106KAHNNNE | C2 | 1 | 2362110 | 2668532 | Extended |  |
| 3 | C1740 | 0805B334K500NT | C3, C9 | 2 | 3150 | 102038 | Extended |  |
| 4 | C1710 | CL21B103KBANNNC | C4 | 1 | 793700 | 2815587 | Basic |  |
| 5 | C49678 | CC0805KRX7R9BB104 | C5, C10, C11 | 3 | 3376720 | 17210081 | Basic |  |
| 6 | C15850 | CL21A106KAYNNNE | C6, C7 | 2 | 1760880 | 9097814 | Basic |  |
| 7 | C7187 | TAJA475K016RNJ | C8 | 1 | 104335 | 109601 | Extended |  |
| 8 | C1525 | CL05B104KO5NNNC | C12, C13 | 2 | 12739000 | 43035408 | Basic |  |
| 9 | C157608 | 0805CG100J500NT | C14 | 1 | 74200 | 110491 | Extended |  |
| 10 | C28323 | CL21B105KBFNNNE | C15 | 1 | 123640 | 3841609 | Basic |  |
| 11 | C84256 | NCD0805R1 | D1, D2, D3, D4, D5 | 5 | 1651500 | 2943298 | Basic |  |
| 12 | C123790 | SMF6.0A | D6 | 1 | 64760 | 64773 | Extended |  |
| 13 | C364279 | SMF5.0CA | D7 | 1 | 217960 | 219713 | Extended |  |
| 14 | C99561 | 1206L025YR | F1 | 1 | 17240 | 17242 | Extended |  |
| 15 | C492413 | PZ254R-11-05P | J1 | 1 | 38030 | 39942 | Extended |  |
| 16 | C165948 | TYPE-C-31-M-12 | J2 | 1 | 332265 | 354541 | Extended |  |
| 17 | C158012 | B2B-XH-A(LF)(SN) | J3 | 1 | 356220 | 356223 | Extended |  |
| 18 | C67272 | IRLML0030TRPBF | Q3, Q4 | 2 | 59800 | 59804 | Extended |  |
| 19 | C28636 | 0805W8F5600T5E | R1 | 1 | 232700 | 481156 | Basic |  |
| 20 | C17730 | 0805W8F5901T5E | R2 | 1 | 24800 | 24897 | Extended |  |
| 21 | C17772 | 0805W8F6801T5E | R3 | 1 | 140700 | 404879 | Basic |  |
| 22 | C17673 | 0805W8F4701T5E | R4 | 1 | 2382500 | 6012017 | Basic |  |
| 23 | C17530 | 0805W8F2701T5E | R5, R11, R20 | 3 | 1309800 | 1528517 | Basic |  |
| 24 | C17513 | 0805W8F1001T5E | R6, R10, R12, R13, R14 | 5 | 28479100 | 35273676 | Basic |  |
| 25 | C17810 | 0805W8F7871T5E | R7 | 1 | 7300 | 7304 | Extended |  |
| 26 | C4382 | 0805W8F5601T5E | R8 | 1 | 128900 | 307717 | Basic |  |
| 27 | C17514 | 0805W8F1004T5E | R9 | 1 | 617500 | 1715600 | Basic |  |
| 28 | C17720 | 0805W8F499JT5E | R15 | 1 | 339900 | 444241 | Basic |  |
| 29 | C149504 | 0805W8F1003T5E | R16, R17 | 2 | 1130500 | 3023133 | Basic |  |
| 30 | C17630 | 0805W8F3300T5E | R18, R19 | 2 | 257700 | 1121019 | Basic |  |
| 31 | C27834 | 0805W8F5101T5E | R21, R22 | 2 | 1571300 | 3150604 | Basic |  |
| 32 | C7262626 | PTV09A-4025F-B103 | RV1 | 1 | 19 | 19 | Extended | < 50 (IC/THT) |
| 33 | C93157 | B3F-1000 | SW1, SW2, SW3 | 3 | 6575 | 6576 | Extended |  |
| 34 | C5456169 | STM32C031K6T6 | U1 | 1 | 863 | 908 | Extended |  |
| 35 | C623655 | MCP4901T-E/SN | U2 | 1 | 1068 | 1068 | Extended |  |
| 36 | C435835 | LDL1117S33R | U4 | 1 | 3543 | 3473 | Extended |  |
| 37 | C27204 | TLV2372IDR | U5 | 1 | 27900 | 27902 | Extended |  |

**RV1 (C7262626) at 19 < 50: accepted by the user as a documented risk** (ordering right after this pass; parts are reserved at payment; 5 boards need ≈ 6). Fallback: if the JLCPCB BOM page can't cover the assembly quantity, mark RV1 "do not place" and hand-solder a PTV09A-4025F-B103 from RS, Farnell/element14 or Digi-Key.
