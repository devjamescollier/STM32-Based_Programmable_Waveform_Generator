# Rev B changelog

Branch `rev-b`. One entry per fix ID: what changed, files touched, verification evidence.
Plan: `REV_B_FIX_PLAN.md`. Baseline: `Hardware/RevB/baseline/SUMMARY.md`.

## Phase 1: gate decisions (2026-12-05)

| Gate | Decision | Notes |
|---|---|---|
| G1 Output load | **A**, high-impedance output | Spec/silk "OUT ≥10 kΩ". No 50 Ω drive (documented, not fixed). |
| G2 Front-panel pot | **A**, Bourns PTV09A | Initially PTV09A-4020F-B103 (C5848782); that LCSC number is absent from the catalog, so the user approved **PTV09A-4025F-B103 (C7262626)**, see HW-12. |
| G3 USB connector | **C**, USB-C with through-hole shell legs, R21/R22 5.1 kΩ CC pull-downs, D6 | **User approval required** of the exact part (MPN, LCSC, stock, Basic/Extended) and footprint before placement. |
| G4 Mounting holes | **B**, outline +5 mm left and right (62 × 48 mm), 4 × M3 | Holes **non-plated** (NPTH). |
| G5 Reset pull-up | **A**, R20 2.7 kΩ PF2 → +3.3V | |
| G6 LED current | **A**, R6, R10, R12–R14 → 1 kΩ | |

Further decisions:
- **D6 = SMF6.0A** (VRWM 6 V) instead of SMF5.0A; LCSC part to be looked up and verified.
- **Keep the 11 pre-existing `silk_edge_clearance` DRC exclusions** (J1 × 9, J2 × 2). Justification: J1 is a right-angle header and J2 an edge-mount USB receptacle; both are deliberately placed at the board edge, so their footprint courtyard/silk outlines cross Edge.Cuts by design. The silk crossing the edge is clipped off by the fab and has no electrical effect. (The J2 exclusions are revisited when J2 is replaced under HW-13.)
- **HW-22 extension:** copy every LCSC number from `Manufacturing/JLCPCB/RevA_archive/Waveform_Generator_JLCPCB_BOM.csv` (archived in the final pre-order pass) into each schematic symbol's `LCSC` field (Rev A schematic fields are empty), so the VER-02 BOM is generated from the schematic.
- Firmware toolchain (`arm-none-eabi-gcc`) is installed by the user before Phase 7.

## Phase 2: schematic

Verification for every entry: `Hardware/RevB/tools/check_sch.sh` (kicad-cli ERC + netlist diff against `baseline/netlist.net`).
Part data: local JLCPCB catalog snapshot dated 2026-10-27 (not live stock; recheck before ordering).

### HW-01: LDL1117S33R replaces LM1117; C7 ceramic
- U4: Value `LDL1117S33R`, LCSC C435835 (ST LDL1117S33R, SOT-223, Extended, snapshot stock 23 017), MPN, Datasheet set. Project symbol `LM1117:LM1117IMP-3.3_NOPB` kept (pins 1 GND / 2 VOUT+tab / 3 VIN match). Footprint unchanged.
- C7: footprint `Capacitor_SMD:C_1206_3216Metric`, 10u, LCSC C9807 (Samsung CL31A106KAHNNNE 10 µF 25 V X5R 1206, Extended, stock 210 680), same part as C2.
- Files: `.kicad_sch`. PCB part (C7 re-footprint, HW-17 widening) follows in Phase 3/4.
- Verify: ERC 0. Netlist diff shows field changes on U4/C7 only; U4.1 = GND, U4.2 = +3.3V, U4.3 = +5V unchanged.
- **[HUMAN pending] datasheet check:** confirm ~14–20 µF effective ceramic on +3.3V lies in the LDL1117 stable region (ST datasheet, stability figures). If not, C7 → 4.7 µF.

### HW-02: VBUS TVS D6
- D6 added: symbol `Device:D_Zener` (K = pin 1, A = pin 2; KiCad's `Diode:SMF*` symbols use A1/A2 pin names, so they don't show polarity), footprint `Diode_SMD:D_SOD-123F` (pad 1 = cathode). Value `SMF6.0A` per user (VRWM 6 V, VBR 7.37 V, VC 10.3 V). LCSC **C123790** (MDD SMF6.0A, SOD-123FL, Extended, snapshot stock 116 792). Alternatives: C178260 (Jingdao), C207260 (Littelfuse).
- K on the J2.1 → TH1 net, now labelled `VBUS` (KiCad net name `/VBUS`, local label). A → GND.
- Verify: ERC 0. Netlist: D6.1 = /VBUS, D6.2 = GND, J2.1 and TH1.2 on /VBUS (renamed from `Net-(J2-VBUS)`).
- Clamp margin: VC 10.3 V < LDL1117 20 V abs max and < TLV2372 16 V abs max (G1-A, so no AD8532 residual risk).
- **Tool defect found and worked around:** the MCP `add/delete_schematic_wire` tools run a junction sync that counts only wire *endpoints*, so they delete any junction where a wire ends partway along another. This deleted the R9/output-line junction at (34.29, 44.45) (it was the only such junction on the sheet). ERC caught it (R9.1 unconnected). Fixed with MCP tools by splitting the output wire at that point, so the junction is recreated at a three-endpoint node. `check_sch.sh` (ERC + netlist diff) runs after every wire edit to catch any recurrence.

### HW-03: C8 → 4.7 µF tantalum, polarized symbol
- C8: symbol `Device:C_Polarized` (pin 1 = + on +5V, unchanged net), Value `4.7u`, LCSC **C7187** (Kyocera AVX TAJA475K016RNJ, 4.7 µF 16 V A-case, 4 Ω ESR, Extended, snapshot stock 241 696). Footprint unchanged (`CP_EIA-3216-18_Kemet-A`).
- VBUS attach capacitance with tolerance: 4.7 µF × 1.1 + C10's 0.1 µF ≈ **5.3 µF ≤ 10 µF** (USB 2.0 limit). *Correction (HW-24): the second +5V capacitor is C11 (U5 decoupling), not C10 (+3.3V); the value is the same. Updated budget with C15 under HW-24.* Under G3-C, C8/C10 stay downstream of F1, so the same figure applies.
- Verify: ERC 0; netlist pins unchanged; fields only. PCB anode-mark check follows in Phase 3.

### HW-04: Q3/Q4 gate bias (R16, R17)
- R16 100 kΩ 1 % 0805, PB5 (Q3 gate) → GND: Q3 off at reset, square path active.
- R17 100 kΩ 1 % 0805, PB9 (Q4 gate) → +3.3V: Q4 on at reset, SIN/TRI muted. The reset state matches the firmware default (square); FW-11 keeps PB9 high.
- Part: LCSC **C149504** (UNI-ROYAL 0805W8F1003T5E, 100 kΩ 1 % 0805, **Basic**, snapshot stock 3 671 721).
- Placed in the signal block beside Q3/Q4, connected by global labels `PB5`/`PB9` and power symbols on the pins (no new wires).
- Verify: ERC 0. Netlist: R16.1 = PB5, R16.2 = GND, R17.1 = PB9, R17.2 = +3.3V. Matches Appendix F.

### HW-05: SW1/SW3 networks (wetting current, debounce)
- R11, R5: 10 kΩ → **2.7 kΩ** 1 % 0805, LCSC **C17530** (UNI-ROYAL 0805W8F2701T5E, Basic, stock 1 784 736).
- C3, C9: 100 nF → **330 nF** X7R 50 V 0805, LCSC **C1740** (Fenghua 0805B334K500NT, *Preferred* (no extended fee), stock 117 377).
- New R18, R19 **330 Ω** 1 % 0805, LCSC **C17630** (UNI-ROYAL 0805W8F3300T5E, Basic, stock 1 874 003), in series between each node and its switch.
- New nets `SW1_RAW` {SW1.2, R18.2} and `SW3_RAW` {SW3.2, R19.2} (local labels; KiCad names `/SW1_RAW`, `/SW3_RAW`). PA9 = {U1.19, R11, C3, R18.1}; PA8 = {U1.18, R5, C9, R19.1}.
- Schematic layout: each switch→node stub was replaced by R18/R19 placed horizontally. Node wires were split at the tap point so every T is a three-endpoint junction. Fields of SW1, SW3 and C9 (the C9 overlap existed in Rev A) were moved for legibility.
- Recomputed (internal pull-up 40 kΩ in parallel → 2.53 kΩ effective): contact current **1.15 mA**, pressed level **0.381 V**, release τ **0.83 ms**, re-closure τ **0.109 ms**. Matches the plan.
- Verify: ERC 0; netlist diff exactly as Appendix F (SW1 and SW3 no longer on PA9/PA8).

### HW-06: NRST pull-up R20 (G5-A)
- R20 **2.7 kΩ** 1 % 0805, PF2 → +3.3V, LCSC **C17530** (Basic; same line as R5/R11). Contact wetting current through SW2 ≈ 3.3 V / 2.7 kΩ ≈ 1.2 mA.
- Schematic: placed in the MCU block on the PF2 wire at U1 pin 6 (the Reset box has no free space); PF2 wire split at the tap point. PCB placement near SW2/J1 per plan (Phase 3).
- Reset release τ with ≈110 nF (C4 10 nF + C13 100 nF, HW-15) = **0.30 ms**.
- Verify: ERC 0; netlist R20.1 = PF2, R20.2 = +3.3V (Appendix F, G5-A).

### HW-07: equal path gains, 3.0 Vpp
- R2 4.7 kΩ → **5.9 kΩ** 1 % 0805, LCSC **C17730** (UNI-ROYAL 0805W8F5901T5E, Extended (no Basic 5.9 kΩ), stock 28 766).
- R7 10 kΩ → **7.87 kΩ** 1 % 0805, LCSC **C17810** (UNI-ROYAL 0805W8F7871T5E, Extended (no Basic 7.87 kΩ), stock 10 024). R8 stays 5.6 kΩ.
- Recomputed from the final values (DAC codes 4…252 = 3.197 Vpp, FW-08):

| Quantity | Value |
|---|---|
| Sine path R4/(R1+R3+R4) | 0.3897 |
| Square path R3/(R2+R4+R3) | 0.3908 (match 0.28 %) |
| U5B gain 1 + R7/R8 | 2.4054 |
| Sine out, unloaded | **2.997 Vpp** |
| Square out, unloaded | **3.005 Vpp** |
| U5B DC level | 1.547 V (sine) / 1.551 V (square); the step is 4 mV |
| U5B swing | 0.048 V … 3.054 V (inside the TLV2372 rail-to-rail range on 5 V) |

- Verify: ERC 0; value/field changes only.

### HW-08: reconstruction filter C1 → 4.7 nF C0G
- C1 2.2 nF → **4.7 nF C0G 50 V ±5 % 0805**, LCSC **C77063** (Murata GRM2165C1H472JA01D, Extended (no Basic 4.7 nF C0G 0805), stock 52 271). Footprint unchanged.
- Recomputed (source R1 560 Ω ∥ load R3+R4 11.5 kΩ = 534 Ω; ZOH sinc included, 200 kS/s, 20 kHz tone):
  - Rev A 2.2 nF: fc 135.5 kHz, image −23.4 dBc.
  - Rev B 4.7 nF: fc **63.4 kHz**, loss at 20 kHz **−0.41 dB**, 180 kHz image **−28.2 dBc**.
- Verify: ERC 0; value/field change only.

### HW-09: U5B feedback capacitor C14
- C14 **10 pF C0G 50 V ±5 % 0805** across R7, LCSC **C157608** (Fenghua 0805CG100J500NT, Extended, stock 111 860). The only Basic 10 pF C0G is 0402 (C32949); the plan specifies 0805, so 0805 is kept.
- Pole 1/(2π·7.87 kΩ·10 pF) = **2.02 MHz**.
- Labels added (Appendix F recommendation): `U5B_INV` = {U5.6, R7.1, R8.2, C14.1}; `U5B_OUT` = {U5.7, R7.2, R15.2, C14.2} (renamed from `Net-(U5B--)` / `Net-(R15-Pad2)`).
- R7 fields moved above the resistor to make room for C14.
- Verify: ERC 0; netlist matches Appendix F.

### HW-10: output TVS D7
- D7 **SMF5.0CA** bidirectional TVS (`Device:D_TVS`, footprint `Diode_SMD:D_SOD-123F`), LCSC **C364279** (MDD SMF5.0CA, SOD-123FL, Extended, stock 131 078; alt. C914432 MCC SMF5.0CA-TP). VRWM ±5 V, VBR 7 V, VC 9.2 V. The signal is at most ±1.55 V.
- J3 signal net labelled `OUT` (KiCad `/OUT`, renamed from `Net-(J3-Pin_2)`) = {C2.1, J3.2, R9.1, D7.2}; D7.1 = GND.
- R9 fields moved to its left to make room.
- Verify: ERC 0; netlist matches Appendix F.
- **[HUMAN pending] leakage check, flagged:** the catalog gives IR = **400 µA max at VRWM = 5 V** (MDD). The datasheet is unlikely to specify 2 V. Typical leakage at ≤ 2 V is far lower (well below VBR) but not guaranteed. Bring-up should check the DC offset and distortion at J3 with D7 fitted (Appendix G step 6). If that is unacceptable, use a lower-leakage bidirectional ESD part in SOD-123F/SOD-323.

### HW-11: output stage (G1-A)
- G1-A selected: no change beyond HW-07/08/09/10. U5 stays TLV2372, C2 stays 10 µF, R9 stays 1 MΩ.
- High-pass corner: 1/(2π·10 µF·10 kΩ) = 1.6 Hz into a 10 kΩ load; 0.016 Hz unloaded (R9 1 MΩ). Into 50 Ω the corner is 1/(2π·10 µF·(49.9 + 50) Ω) = 159 Hz and the bottom of the swing clips. Documented, not fixed (DOC-01, silk "OUT ≥10 kΩ" in HW-20).
- Files: changelog only.

### HW-15: NRST capacitor at the MCU (C13), C4 → 10 nF
- New C13 **100 nF X7R 0402**, PF2 → GND, LCSC **C1525** (Samsung CL05B104KO5NNNC, 16 V, **Basic**, stock 22 560 770). Drawn at U1 pin 6, below the PF2 tap shared with R20.
- C4 100 nF → **10 nF X7R 50 V 0805**, LCSC **C1710** (Samsung CL21B103KBANNNC, **Basic**, stock 1 669 883). Stays at SW2/J1 for ESD and bounce. Total ≈ 110 nF, so reset timing is unchanged (τ 0.30 ms with R20).
- Verify: ERC 0; netlist C13.1 = PF2, C13.2 = GND (Appendix F). PCB placement ≤ 1.5 mm from U1 pin 6 in Phase 3.

### HW-14 (schematic part): U2 VREF bypass C12
- New C12 **100 nF X7R 0402**, +3.3V ↔ GND, LCSC **C1525** (Basic, same line as C13). Drawn beside U2's Vref pin. On the schematic it shares nets with the other +3.3V bypass caps, so its function depends on the PCB placement across U2 pin 6 / pin 7 (Phase 4, HW-14).
- Verify: ERC 0; netlist C12.1 = +3.3V, C12.2 = GND.

### HW-18 (schematic part): TH1 → F1
- Reference TH1 → **F1** (symbol and instance data; no `TH1` remains in the schematic). LCSC **C99561** (Littelfuse 1206L025YR, 250 mA hold / 500 mA trip, 16 V, 1206, Extended, stock 6 230), MPN set. Datasheet = the JLCPCB catalog link for C99561. A vendor URL was not used because one could not be verified offline.
- Verify: ERC 0; netlist (with rename TH1=F1) F1.1 = +5V unchanged, F1.2 = /VBUS (from HW-02).
- PCB part (Update Footprint from Library + 180° on F1/R7/C9; remove the 3 exclusions) follows in Phase 3.

### HW-19 (schematic part): LED designators and resistor values (G6-A)
- Designators swapped (designator only; symbols, pins and nets unchanged): Rev A D2/R13 (PB7, square) → **D3/R14**; Rev A D3/R14 (PB4, triangle) → **D2/R13**. Result: D1/R12 = sine (PB6), D2/R13 = triangle (PB4), D3/R14 = square (PB7), so the PCB order top to bottom is D1, D2, D3.
- R6, R10, R12, R13, R14: 220 Ω → **1 kΩ** 1 % 0805, LCSC **C17513** (UNI-ROYAL 0805W8F1001T5E, **Basic**, stock 44 597 805). LED current ≈ (3.3 − 2.0) V / 1 kΩ ≈ 1.3 mA.
- Verify: ERC 0. Netlist diff with rename map (D2↔D3, R13↔R14) shows only KiCad auto-net renames `Net-(D2-A)` ↔ `Net-(D3-A)`; PB4/PB6/PB7 pin assignments unchanged.
- PCB silkscreen labels (SIN/TRI/SQR/AMP/FREQ) follow in Phase 5.

### HW-22 (partial): schematic hygiene
- LCSC copied from `Manufacturing/JLCPCB/RevA_archive/Waveform_Generator_JLCPCB_BOM.csv` (archived in the final pre-order pass) for every unchanged assembled part (C2, C5, C6, C10, C11, D1–D5, J1, J3, Q3, Q4, R1, R3, R4, R8, R9, R15, SW1–SW3, U1, U2, U5); changed and new parts carry their Rev B LCSC numbers (entries above). MPN set on every assembled symbol from the catalog's manufacturer part number.
- Datasheet: kept the vendor links that ship with the KiCad library symbols (U1 ST, U2 Microchip, U5 TI, Q3/Q4 Infineon); all others now use the JLCPCB catalog datasheet link for the LCSC part. This replaces the `lcsc.com/datasheet/<C#>.pdf` and `st.com/…/ldl1117.pdf` URLs written earlier in Phase 2, which were constructed and could not be verified offline.
- C11 value normalised `100nF` → `100n`.
- Audit (`tools/audit_fields.py`) remaining gaps: TP1–TP4 (not assembled; excluded from BOM/CPL in VER-02/03), J2 and RV1 (HW-12/HW-13 pending), **U5 units B and C** (MCP tools edit only the first unit of a multi-unit symbol).
- **Open:** title block Rev B/date (no MCP tool); U5 unit B/C fields. Pending user choice: hand-edit vs [HUMAN] steps.
- Validator note: `validate_schematic` reports an indentation-only mismatch in MCP-written field blocks (parens balanced, kicad-cli parses OK); Eeschema normalises it on save.
- Verify: ERC 0; netlist pin assignments unchanged by this step.

### HW-12: RV1 → Bourns PTV09A (G2-A, user-approved variant)
- Planned C5848782 (PTV09A-4020F-B103) is absent from the 2026-10-27 snapshot (likely out of stock). **User chose PTV09A-4025F-B103, LCSC C7262626** (Extended, snapshot stock 91, through-hole).
- Decoded from the Bourns PTV09 datasheet (bourns.com/docs/Product-Datasheets/PTV09.pdf, read 2026-12-05):
  - "4" = Horizontal/Rear Mount, bushingless (shaft perpendicular to the PCB).
  - "0" = no detent.
  - "25" = 25 mm shaft (vs 20 mm in the plan's part; the only difference).
  - "F" = flat insulated shaft.
  - "103" = 10 kΩ. The taper letter "B" is not decoded in this datasheet; the user should confirm linear taper on the LCSC page.
- Footprint `Potentiometer_THT:Potentiometer_Bourns_PTV09A-1_Single_Vertical` checked against the datasheet's "Recommended PCB layout (Horizontal/Rear Mount)":
  - 3 × Ø1.0 mm at 2.5 mm pitch ✓
  - 2 tab holes, 1.8 × 2.2 mm slots, 10.6 mm outer-to-outer = **8.8 mm c-c** ✓ (KiCad: Ø2.2 mm round at 8.8 mm c-c)
  - 7.0 mm pin-row-to-tab-line ✓
  - tabs centred on pin 2 ✓
  - Tab pads (MP) have no net.
- Connections unchanged: pin 1 → +3.3V, wiper → PA0, pin 3 → GND.
- **[HUMAN pending, before ordering] rotation direction:** the datasheet schematic has no CW marking and the front view does not number the terminals. The KiCad footprint also appears mirrored relative to the datasheet layout (which may be drawn as a bottom view). Check a physical PTV09A with a meter: shaft toward you, turn clockwise, and confirm that resistance 1→2 *decreases* (wiper moves toward pin 1 = +3.3V, so PA0 rises). If it increases, swap the RV1 pin-1/pin-3 nets in the schematic before fabrication (plan: do not invert in firmware).
- Verify: ERC 0; netlist pins unchanged; field/footprint change only. PCB placement and courtyard check in Phase 3.

### HW-22 (continued): title block and U5 unit fields, scripted edit (user-approved)
- Script `tools/patch_sch_hw22.py`, run with Eeschema closed; git is the backup. Diff limited to: title block `rev "A"→"B"`, `date "2026-07-25"→"2026-12-05"` (company "James Collier" unchanged); LCSC C27204 + MPN TLV2372IDR added to U5 units B and C.
- Audit after the patch: only TP1–TP4 (not assembled) and J2 (HW-13 next) lack LCSC/MPN/Datasheet. ERC 0.
- **[HUMAN, later]:** open the schematic in Eeschema once and save, so KiCad normalises the hand/MCP-written formatting.

### HW-13: USB-C receptacle (G3-C, user-approved part)
- J2: **Korean Hroparts TYPE-C-31-M-12**, LCSC **C165948** (16-pin, 4 through-hole shell legs + 2 NPTH locating pegs, Extended, snapshot stock 367 975), approved by the user before placement. Symbol `Connector:USB_C_Receptacle_USB2.0_16P` (mirrored), footprint `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` (pad names match symbol pins 1:1; courtyard 10.6 × 9.4 mm).
- R21, R22 **5.1 kΩ** 1 % 0805, CC1/CC2 → GND, LCSC **C27834** (UNI-ROYAL 0805W8F5101T5E, **Basic**, stock 2 881 590).
- Nets: A4/A9/B4/B9 → `VBUS` (+ F1.2, D6.K); A1/A12/B1/B12 + SH → GND; A5 → R21.1, B5 → R22.1; D+/D−/SBU (A6, A7, B6, B7, A8, B8) no-connect.
- **PWR_FLAG #FLG02 added on GND** (at the J2 shield pin). Justification: the old micro-B symbol's GND pin was a power-output type that drove GND for ERC. The USB-C symbol's pins are passive, so without a flag ERC reports `power_pin_not_driven` on GND. GND is physically supplied by the USB connector.
- Schematic layout (user-approved scripted, cosmetic): the SWD HEADER block was shifted +22.86 mm into empty space and the USB MODULE border enlarged (`tools/patch_sch_hw13_layout.py`). On first run the script mis-anchored (the MCP had written `sheet_instances` with space indentation), appending the 6 border segments after the file's root. Caught visually and moved inside the root; script fixed. F1 and D6 moved into the USB box's right column; the three Rev A no-connect flags were reused by aligning J2's D−/D−/D+ pins onto them (there is no MCP tool to delete no-connect flags).
- Verify: ERC **0**. Netlist: R21.2 = GND, R22.2 = GND (Appendix F, G3-C); VBUS = {J2 VBUS ×4, F1.2, D6.K}; J2.SH = GND; F1.1 = +5V. The old micro-B pins 1–5 are gone as expected.

### Phase 2 exit (schematic)
- ERC: **0 errors, 0 warnings** (`phase2/erc.json`).
- Netlist diff vs baseline: `phase2/netdiff.txt`. `tools/check_appendix_f.py`: **61 changes, all explained** by Appendix F / G3-C / designator renames; **0 unexplained, 0 missing** (`phase2/appendix_f_check.txt`).
- HW-22 open item: TP1–TP4 have no LCSC/MPN/Datasheet; they are not assembled and are excluded from BOM/CPL in VER-02/03.

## Phase 3 preparation (before F8)

### HW-03 fix: restore C8 symbol UUID
- Found with `tools/check_uuid_links.py`: the MCP `replace_schematic_component` (C → C_Polarized, HW-03) gave C8 a **new symbol UUID**. F8 matches footprints by UUID, so it would have deleted C8's placed and routed footprint and added an unplaced one. Restored the original UUID `f3d5e990-fa3a-4e2e-a8a7-de9af8839651` (one token, Eeschema closed).
- After the fix, every PCB footprint resolves to its symbol except the old micro-B J2, which is meant to be deleted. Renames TH1→F1, D2↔D3, R13↔R14 resolve by UUID as intended.
- This commit also contains the user's Eeschema normalising save (HW-22 [HUMAN] item done). That save set the project `sch_revision` to B and renamed the root sheet name in `.kicad_pro` from `Signal_Generator_PCB` to the project name (KiCad's own change; no electrical effect).
- Verify: ERC 0; `check_appendix_f.py` 61 explained / 0 unexplained.

### F8 "Add 'Do not place' fabrication attribute" on C7 and RV1, investigated
- Schematic: C7 and RV1 have `(dnp no)`, `in_bom yes`, `on_board yes`, `in_pos_files yes`. There is no variant data in the file, and C7's block is identical to C2's apart from the reference and cosmetic justify. `.kicad_pro` has `"variants": []`. The library footprints (C_1206_3216Metric, PTV09A-1) carry only `(attr smd/through_hole)`.
- Live board (read-only IPC audit, `tools/ipc_footprint_audit.py`): no footprint has DNP. All 49 footprints match disk in position, rotation and DNP; only TP1–TP4 are excluded from BOM/position, as expected.
- Conclusion: no stored flag to remove. The action appears only on the two footprints F8 will **replace** (C7 Kemet-A → 1206, RV1 TC33 → PTV09A), so it comes from KiCad 10.0.5's footprint-replacement path. Check after F8: IPC audit for DNP on C7/RV1, plus `kicad-cli pcb drc --schematic-parity` (a DNP mismatch with the symbol shows as a parity issue). If set, clear it on those two footprints.
- PCB editor "unsaved" marker after opening and cancelling C7 Footprint Properties: the IPC audit shows no position/rotation/DNP difference from disk, and disk = git HEAD. The user was advised to File → Revert.

## Phase 3: Update PCB from Schematic ([HUMAN] F8, done by user 2026-12-05)
- User ran F8 (re-link by reference **off**; delete footprints without symbol, replace footprints, update fields **on**): 0 errors.
  - C8 updated in place (value only).
  - Old micro-B J2 removed; new footprints added outside the board.
  - Renames TH1→F1, D2↔D3, R13↔R14.
  - KiCad listed "Add 'Do not place'" for C7 and RV1 (the two footprint swaps), but it did not stick: a second F8 showed no actions.
- Verification (automatic):
  - `check_uuid_links.py`: **61/61 footprints** resolve to their symbols.
  - IPC audit: **no DNP on any footprint**; only TP1–TP4 excluded from BOM/position (as Rev A).
  - `kicad-cli pcb drc --schematic-parity`: **0 schematic parity issues** (`phase3/drc_after_f8.json`).
- Post-F8 DRC, the new baseline for Phase 3/4 work: 62 violations (+ 3 + 9 excluded) and 37 unconnected. All attributable to:
  - RV1's larger PTV09A footprint at the old TC33 location (overlaps SW1 and old traces);
  - C7's 1206 pads against old +3.3V copper;
  - Rev A PA8/PA9 copper now on `SW1_RAW`/`SW3_RAW` (HW-05 rework);
  - dangling leftovers at the old J2/RV1 pads;
  - new, unplaced footprints.
  Nothing unexplained.
- Excluded warnings now: 3 × `lib_footprint_mismatch` (HW-18 removes them) and 9 × `silk_edge_clearance` (J1). The two J2 exclusions disappeared with the old micro-B.
- **RV1 mounting tabs (pads "MP"):** left **unconnected**, by decision. The PTV09 shaft is insulated (datasheet), so there is no knob ESD path to ground. Tying the tabs to GND would need a symbol change and add a netlist change outside Appendix F. The two F8 warnings "No net found for component RV1 pad MP" are therefore expected and accepted.
- `.kicad_pro`: KiCad reordered `used_designators` (no content change).

## Phase 3: outline and placement (2026-12-05)

### HW-21 (outline part, moved forward from Phase 5 because placement depends on it)
- Edge.Cuts left 131.45 → **126.45**, right 183.45 → **188.45** (62 × 48 mm). Done over IPC in one undoable commit (`tools/ipc_outline_g4b.py`); J1 (top) and J2 (bottom) stay at their edges.
- Hole conflicts found while checking G4-B against real courtyards: TL corner blocked by TP1, TR corner blocked by J1 (its courtyard reaches past the old edge) and SW2, BR corner taken by RV1. **User chose four irregular M3 NPTH holes:** (129.95, 123.55), (129.95, 87.0), (155.5, 82.55), (184.95, 108.0). All four are checked clear of courtyards and of copper within 0.5 mm of the hole edge. To be added as H1–H4 via the schematic (Mechanical:MountingHole) + F8.
- The MCP `add_mounting_hole` IPC handler was **not used**: it draws an Edge.Cuts circle (routed cut-out, no footprint/keep-out) and reads `x`/`y` while the tool schema sends `position.x/y`, so it would place at (0, 0).

### Placement of new and changed footprints
- Method: live geometry over IPC (`tools/ipc_geometry.py`) → offline checker (`tools/placecheck.py`: rotated courtyards, hole keep-outs, outline; self-test reproduces all 61 live courtyards) → v1 6 conflicts, v2 2, **v3 0** → applied over IPC in one undoable commit (`tools/ipc_apply_placement.py`) → saved by KiCad itself (IPC `board.save()`).

| Ref | Position (rot) | Notes |
|---|---|---|
| RV1 | (174.90, 122.35) 0° | bottom-right corner; courtyard 173.73–188.18 × 112.96–126.73 |
| SW1 | (173.30, 106.70) | **incidental move −0.5 mm x**, to clear the right-edge M3 hole (user-approved) |
| C3, R11 | x 170.55 | **incidental move −0.5 mm x** (HW-05 allows up to 1.5 mm), for R18/SW1 |
| R18 | (172.62, 114.68) 90° | between R11 and RV1, below SW1 |
| R5 | (162.90, 121.90) −90° | moved next to C9 (HW-05) |
| R19 | (162.90, 117.70) 90° | between C9/R5 and SW3 pin 2 |
| R16 | (152.50, 90.63) 90° | beside Q3, pads level with Q3 gate/source (HW-04) |
| R17 | (144.90, 105.15) 0° | west of U1, between R8 and C6 (HW-04) |
| C5 | (146.35, 108.40) 90° | beside U1 pins 4/5 (HW-14) |
| C13 | (146.90, 111.90) 90° | ≈1.2 mm from U1 pin 6 (HW-15) |
| C12 | (135.995, 102.55) 0° | above U2 pins 6/7 (HW-14) |
| C10 | (134.10, 112.25) −90° | just below U2 pin 1 (HW-14) |
| C14 | (141.60, 102.24) 90° | beside R7 for now (HW-16 moves R7/R8/C14 to U5) |
| D7 | (171.70, 98.60) 90° | between C2 and R9 on the OUT trace. The plan's (176.6, 99.0) is inside J3's courtyard |
| R20 | (171.30, 88.60) 90° | left of SW2, below J1 |
| J2 | (139.00, 122.90) 0° | USB-C, housing front flush with the bottom edge (fab/courtyard front = +4.15 mm) |
| F1 | (142.30, 115.00) 90° | beside J2's right VBUS pad (**moved**: the deeper USB-C courtyard covers its old spot) |
| C8 | (134.70, 115.95) 180° | **moved −3.0 mm x** to open room above J2's CC pins |
| D6 | (131.00, 117.00) 90° | new left margin, next to J2's left shield leg. ≈5.5 mm from VBUS pad A4/B9; the plan's ~3 mm is not reachable around the USB-C courtyard (deviation) |
| R21, R22 | (138.10 / 140.10, 115.20) 90° | ≈2 mm from CC1/CC2 pads (≤ 5 mm ✓) |

- Verify (`phase3/drc_after_place.json`): **0 schematic parity issues, 0 courtyard overlaps**. 180 copper violations and 35 unconnected items, all from new and moved parts sitting on Rev A copper, which the Phase 4 rework handles.
- Note: `lib_footprint_mismatch` now also reports **D6, D7 and J2** (fresh from the library via F8) and F1 (its exclusion is position-keyed and F1 moved). To investigate with HW-18.

### Finding: IPC footprint updates strip 3D models (tool limitation), deferred restore
- Comparing commits bf3506d → 35f14b9: the 22 footprints moved via `kipy` `update_items` lost their `(model …)` 3D reference, KiCad 10's `(units …)` pin metadata, and (J2) `pad_prop_mechanical` on the 4 shield pads. Pads, nets, positions, fields and attributes are intact (normalised diff). TP1–TP4 never had models (Rev A). The Edge.Cuts edit lost nothing.
- Remedy, recorded as a required step before release: after all IPC footprint moves (Phase 3 + Phase 4), **one [HUMAN] Tools → Update Footprints from Library** pass for all footprints, which restores model/units/pad properties. HW-18's +180° on F1, R7 and C9 is applied over IPC immediately before it, so their pads return to the current absolute positions. Verification: per-pad absolute position + net vs the snapshot `phase3/geom_after_place.json` (and later snapshots), model present on every assembled footprint.
- `lib_footprint_mismatch` on D6, D7 and J2 is **field-only**: these library footprints carry their own Datasheet/Description values, which F8 "update fields" overwrote with the symbol's. Pads, graphics and attributes were verified identical to the library. They get justified exclusions in HW-18 (re-running F8 would re-create the difference).

### HW-21 (schematic part): mounting holes H1–H4
- Added 4 × `Mechanical:MountingHole` (no pins), footprint `MountingHole:MountingHole_3.2mm_M3` (NPTH Ø3.2), with a heading "MOUNTING HOLES (M3, NPTH, not assembled)" below the regulator block. Added via schematic + F8, per rule 2 (no invented PCB items).
- The MCP created them with `in_bom yes` / `in_pos_files yes`; **[HUMAN]** set "Exclude from BOM" and "Exclude from position files" in Eeschema during the next F8 step.
- Verify: ERC 0; no new nets; `check_appendix_f.py` 61 explained / 0 unexplained.
- Also noted: the IPC outline edit changed the Edge.Cuts stroke type `default` → `solid` (visually identical on Edge.Cuts).

### Phase 3 end: H1–H4 via F8 and placement (2026-12-05)
- User: H1–H4 set to exclude from BOM and position files (verified in the schematic), then F8. The change list was only "add H1–H4" plus **"Update unit metadata"** on the 22 IPC-moved footprints. F8 restored the `(units …)` data the IPC moves had dropped (verified: 0 footprints without units). 3D models and J2's `pad_prop_mechanical` remain for the final library update.
- H1–H4 placed over IPC at (129.95, 123.55), (129.95, 87.0), (155.5, 82.55), (184.95, 108.0); `placecheck.py`: no courtyard or edge problems. Saved by KiCad.
- Verify (`phase3/drc_phase3_end.json`): links 65/65, **parity 0**. H-related DRC items: H3 `hole_clearance` vs B.Cu GND zone (stale fill; Phase 4 refill) and H1 reference silk over D6 (Phase 5 silk cleanup). Remaining violations are Phase 4 rework, as listed earlier.
- Geometry snapshot for the final library-update check: `phase3/geom_phase3_end.json`.
- **Phase 3 exit:** all footprints placed. The ratsnest covers the new and changed connections, plus Rev A copper that now sits under moved parts or carries re-assigned nets; this is cleared in Phase 4.

## Phase 4: layout rework

Tooling (`tools/copper.py`): live copper dump over IPC; SVG/PNG region render; a clearance checker for planned copper (0.20 mm copper, 0.50 mm edge, 0.25 mm hole), negative-tested on deliberate violations (all 3 classes caught); apply = one undoable IPC commit; then KiCad saves; then kicad-cli DRC (`tools/drc_summary.py`). Track creation over IPC carries no 3D data, so nothing is lost. Plans are kept in `phase4/plan_*.json`.

### HW-05 (PCB): SW1/SW3 button networks
- R18 rotated to −90° and R5 to 90° (pins face their nets; incidental rotations).
- Deleted 31 Rev A segments (old PA9→SW1, PA8→SW3→old R5, stale +3.3V/PA0/GND stubs to the moved/old RV1, R5, C3, R11 pads).
- New routes (F.Cu unless stated):
  - PA9 = U1.19 → C3.1 → R11.2 → R18.1.
  - SW1_RAW = R18.2 → SW1.2, plus the SW1 pin-2 pad link.
  - PA8 = U1.18 → trunk x 161.4 → C9.2, R19.1, R5.2.
  - SW3_RAW = R19.2 → SW3.2, plus the SW3 pin-2 pad link.
  - PA0 rerouted at y 116.75 to RV1.2.
  - +3.3V: RV1.1 and R5.1 drop to the y 125.15 rail. R11.1 uses a 4.7 mm **B.Cu hop** (x 169.3, y 114.9–119.6) under the PA0/SW3_RAW traces (justified: no F.Cu corridor between the SW3 pin-2 link and R18; ≤ 5 mm).
  - C3.2 GND to the existing via.
- Verify: checker clean before apply. DRC: **0 unconnected items in the SW1/SW3/RV1 area**; the remaining area items are stale B.Cu zone fill (refill in HW-16).

### HW-12 (PCB): RV1 tabs vs Rev A +3.3V feed
- DRC found Rev A's J1-pin-5 +3.3V feed (x 182.25) running through RV1's new mounting-tab pads (a pre-existing copper conflict the plan checker does not see). Rerouted: x 182.25 down to y 112.7 → west to x 177.0 (above the tabs, 0.3 mm from them) → down to the +3.3V rail at y 125.15.
- RV1.3 (GND, THT) connects to the B.Cu GND pour directly; the extra F.Cu GND jog and the old RV1 GND via were removed.
- Verify: checker clean; the RV1-tab shorts are gone (`phase4/drc_after_hw05_hw12.json`).

### HW-06 (PCB) and HW-10 (PCB): R20 relocation, D7 orientation (one board save; logged together)
- **R20**: Phase 3 position (171.3, 88.6) sat on the Rev A SYS_SWDIO trace (y 89.95), and there was no F.Cu path to PF2 or +3.3V without crossing SWCLK/SWDIO. Moved to the new right margin **(184.0, 90.6) 90°** (courtyard clear).
  - R20.2 taps the J1 +3.3V vertical (x 182.25) with a 1.75 mm stub.
  - R20.1 reaches SW2's right pin-2 pad (PF2, THT) through a **3.5 mm B.Cu hop** under the +3.3V trace (via at (184.0, 93.3)). ≤ 5 mm; justified: the +3.3V vertical separates R20 from SW2 on F.Cu.
- **D7**: rotated 90° → −90°, so pad 2 (OUT) lies on the existing OUT trace (y 99.71) and pad 1 (GND) faces R9's GND trace; the GND jog joins it at x 174.
- Verify: checker clean; DRC lists no R20/D7 errors or unconnected items; parity 0.

### HW-14 (rotations) and west-side cleanup
- C12 rotated to 180°: pad 2 (GND) is directly above U2 pin 7 (GND) and pad 1 (+3.3V) directly above U2 pin 6 (VREF), as HW-14 intends.
- C5 rotated to −90°: pad 1 (+3.3V) faces U1 pin 4, pad 2 (GND) faces U1 pin 5 and the GND via at (146.45, 110.60), as HW-14 intends. Both are incidental rotations.
- Removed 22 items of **dead Rev A copper** that now shorted new or moved pads (list and reasons in `phase4/plan_cleanup_west.json`):
  - GND jumpers through C12.1, plus the via at (137.0, 102.2);
  - the +3.3V stub over C10.2 (replaced by a C10.1 → U2.1 link);
  - the old C8 GND stub over C8.1;
  - +5V stubs to the old C8/F1 pads;
  - the old micro-B VBUS run across J2's CC/D± pads;
  - PB0's run under R21/R22/F1;
  - GND stubs and a via under R17.2;
  - the U1.4 +3.3V link now over C5.2.
- DRC after cleanup: shorts 18 → 6, mask bridges 32 → 10, parity 0; unconnected 30 (the links to be re-made in the west-side routing).

### HW-02/HW-13 (PCB): USB-C power entry; HW-16: MOSI/PB0 rework (`phase4/plan_pwr.json`)
- **+5V now runs almost entirely on F.Cu**: C11 → x 140.2 drop, which keeps Rev A's 2 mm B.Cu hop (vias (140.2, 105.9) and new (140.2, 107.9)) under the +3.3V horizontal → y 113.0 bus → C8.1 (west), F1.1, U4.3 (east). The rest of the Rev A +5V B.Cu trunk (≈ 9 mm) and the via that sat on F1.2 are removed (Appendix C: +5V B.Cu 11.3 mm → 2 mm).
- **VBUS**: J2 left pair → D6.1 and right pair → F1.2 on F.Cu (0.5 mm). The two pairs are joined by a **4.9 mm B.Cu link** under J2's pad row. Justified: the CC pins lie between the pairs and R21/R22 sit above them; this is the usual USB-C practice.
- **CC1/CC2**: R21.1/R22.1 straight down into A5/B5 at 0.2 mm, ≥ 0.24 mm from the neighbouring SBU/D± pads.
- **GND**: R21.2–R22.2 link + via (136.9, 114.29); C8.2 and C10.2 share the via (133.35, 114.60), ≤ 1 mm from C10 pad 2 (HW-14); D6.2 via (131.0, 114.5); J2 A1/B12 and B1/A12 tied to the shield legs. The Rev A GND vertical at x 134.4 (old shield → old C10) and dead micro-B GND stubs under J2 were removed.
- **SPI1_MOSI**: drops to B.Cu directly under U2 pin 4 (via (137.9, 110.6)) and joins the existing B.Cu run. Its F.Cu run along y 112.25 is gone.
- **PB0**: via at the end of its U2 stub (135.36, 111.66) → B.Cu along y 113.3 → existing B.Cu hop to U1.15 (its F.Cu run under R21/R22/F1 was removed earlier).
- Verify: checker clean (after fixing two findings: +5V vs +3.3V crossing → keep the 2 mm hop; CC2 jog 0.063 → 0.24 mm). DRC: **no non-zone errors in the power-entry area**; unconnected 30 → 16; parity 0 (`phase4/drc_after_pwr.json`).
- D6 VBUS loop: D6.1 → J2 VBUS ≈ 5.6 mm of 0.5 mm trace; D6.2 GND via at 1.1 mm; return through the B.Cu pour to J2's shield legs.

### HW-14/HW-15/HW-17 (PCB): U1-west decoupling, NRST cap, +3.3V feed (`phase4/plan_u1w.json`)
- C13 rotated to −90° (PF2 pad toward U1 pin 6). C5 **nudged 0.35 mm south** to (146.35, 108.75) so the U1 pin-4 link passes between its pads with 0.225 mm to C5.2 (incidental move; courtyard clear).
- **HW-17**: Rev A's 0.2 mm feed (x 145.545) replaced:
  - U4.2 → C7.1 at **0.4 mm** (jog at y 117.4, clear of U4.3; replaces a 0.2 mm diagonal);
  - C7.1 → C5.1 at **0.5 mm** along x 145.0 (0.375 mm from C5.2);
  - C6.1 branch at 0.5 mm.
  The redundant PB0 via at (144.55, 114.15) was removed (PB0 already continues on B.Cu).
- U1.4 → C5.1 (0.3 mm); R17.2 → C5.1; U1.5/C5.2 keep the GND via (146.45, 110.60).
- **HW-15**: C13.1 (PF2) → U1 pin 6 (0.2 mm, ≥ 0.225 mm from pin 7); C13.2 → new GND via (146.9, 113.05).
- **HW-14**: C6.2 → new dedicated GND via (142.9, 105.5); via-to-pad edge 0.65 mm (≤ 1 mm ✓).
- Verify: checker clean (after one finding: U1.4 link 0.03–0.08 mm from C5.2 → C5 nudge). DRC: **0 non-zone errors board-wide**; unconnected 16 → 10; parity 0 (`phase4/drc_after_u1w.json`).

### HW-14 (C12), HW-04 (R17), HW-09 (C14) PCB links (`phase4/plan_c12.json`, `plan_r17_r8.json`, `plan_c14.json`)
- **C12**: U2.7 → C12.2 (GND) and U2.6 → C12.1 (VREF), each a straight 1.75 mm stub. C12.2 → GND via (135.0, 101.6), pad-to-via 0.65 mm (≤ 1 mm ✓). U2.5's orphaned GND stub gets its own via (137.9, 102.3).
- **R17**: rotated 0° → 180° (incidental), so PB9 is on the east pad. PB9 → U1's PB9 trace in one 2.6 mm segment. R17.2 (+3.3V) joins the x 145.0 feed. The earlier R17 → C5.1 link was removed.
- **R8**: R8.1 GND → via (147.5, 104.4), 0.75 mm.
- **C14**: across R7 in place (two 2.2 mm links; pad-to-pad ≈ 0.8 mm ≤ 1 mm ✓, HW-09).
- Verify: checker clean for each plan. DRC (`phase4/drc_after_c14.json`): **0 non-zone errors; unconnected 2, both GND via-to-via pairs joined by the B.Cu pour after refill**; parity 0.

### HW-16 item 3: U5B inverting-input node (`phase4/plan_u5.json`), user-chosen full rework
- Moves (courtyards checked):
  - **R7** (135.6, 100.6) **180°**, horizontal directly under U5 pins 6/7 (INV pad under pin 6, OUT pad under pin 7). 180° because R7's Rev A footprint geometry is internally flipped (HW-18); the HW-18 +180° then library update keep these absolute pads.
  - **C14** (138.35, 101.3) 90°, beside R7.
  - **R8** (132.9, 101.25) 90°, under U5's west end, GND via (132.4, 102.75) 0.65 mm from its pad.
- **DAC** route shifted from x 132.7 to x 131.6 (still F.Cu only) to make room for R8. C12's GND via moved to (134.6, 102.55), ≤ 1 mm from C12.2. U2.5's GND via moved to (138.9, 103.8).
- Removed: the old INV route (F + 7.9 mm B.Cu + 2 vias), the OUT branch to the old R7/C14, R8's old GND via.
- Result: **`U5B_INV` = 9.2 mm, all F.Cu, 0 vias** (Rev A: 7.9 mm on B.Cu; before this step ≈ 18 mm incl. 7.9 mm B.Cu). The plan's ≤ 5 mm is **not fully met**: ~1.8 mm goes to R8 and ~5 mm to C14, which sits next to R7 because C12/U2 occupy the space below. Recorded as a deviation; the node is now short, top-only, and away from SPI/B.Cu.
- No +5V or SPI1_SCK changes were needed (no extra vias).
- Verify: checker clean; DRC 0 non-zone errors, unconnected 2 (GND via pairs for refill), parity 0 (`phase4/drc_after_u5.json`).

### HW-16 item 4: SPI1_SCK (`phase4/plan_sck.json`)
- The middle section now runs on **F.Cu** along y 103.25 (x 141.0 → 148.4) through the strip freed by moving R7/C14/R8. B.Cu remains only for two hops: U2 → past the +3.3V run and +5V drop (≈ 6.2 mm), and under PB9/PB5 into the U1 pin-27 pocket (≈ 5.4 mm). Pin 27 is boxed in by PB5 (NW) and SWCLK (E), as in Rev A.
- **SCK on B.Cu: 19.0 mm → 11.6 mm.** No B.Cu passes under U5, R1–R4, C1, Q3/Q4 or R7/R8/C14. The plan's "one hop ≤ 5 mm" is **not fully met** (two hops); deviation recorded.
- Verify: checker clean; DRC 0 non-zone errors, parity 0.

### HW-14: U5 pin-4 GND via (`phase4/plan_u5gnd.json`)
- New GND via at (133.1, 93.3), **0.9 mm** from U5 pin 4 (Rev A via (134.0, 90.75) was 2.55 mm away; kept as extra GND).
- Via-to-via, U5 pin 4 (133.1, 93.3) → C11 GND (143.7, 98.75): 11.9 mm, which exceeds the ≤ 6 mm target. The pins are on opposite corners of U5, and C11 sits east of the +5V pin with its GND via 1.1 mm from pad 2. The straight B.Cu return line between them passes *below* the SIN/TRI B.Cu segment at x 139.85 (y 89.95–95.45), so that segment does not cut it. The segment stays (it hops SIN/TRI under the U5A−/U5B+ F.Cu traces) and is stitched both sides in the pour step.

### HW-16 item 1: F.Cu GND pour; B.Cu zone to G4-B outline (`tools/ipc_zones_hw16.py`)
- New **F.Cu GND zone**: whole board inset 0.5 mm (126.95–187.95 × 79.55–126.55), clearance **0.25 mm**, minimum width **0.20 mm**, priority 0, islands always removed. **Thermal reliefs on PTH pads only; SMD pads solid** (plan: "thermal reliefs on through-hole pads"). That setting resolves 3 `starved_thermal` errors on SMD GND pads (R8.1, J2.A12, J2.B1) without changing any rule.
- B.Cu GND zone outline moved from the Rev A rectangle to the G4-B board edge. Its settings are unchanged (clearance 0.5, min width 0.25, thermal 0.5/0.5, islands removed).
- Refilled over IPC, saved by KiCad, and DRC run with `--refill-zones`.
- **Verify (`phase4/drc_after_pour.json`): 0 errors, 0 unconnected, 0 schematic-parity issues.** Remaining: 7 `lib_footprint_mismatch` warnings (HW-18) and 52 silkscreen warnings (Phase 5). No copper-sliver or island errors reported.

### HW-16 items 2/4/5: stitching, slivers, B.Cu report (`phase4/plan_stitch.json`, `phase4/bcu_report.txt`)
- **50 GND stitching vias** (0.6/0.3) from `tools/stitch.py`: 13 edge-row (1.5 mm in), 15 grid (5 mm), 13 analog ring (around U2, U5, R1–R4, C1, Q3/Q4, R7/R8/C14, R15, C2, J3, C11, C12), 9 flanking B.Cu signal segments > 3 mm. Each is outside all courtyards, ≥ 0.55 mm from other-net copper, ≥ 0.8 mm from holes, ≥ 1 mm from the edge, ≥ 2 mm from other GND vias. 276 candidates; rejected: courtyard 132, track 66, pad 17, too near another GND via 11. Edge rows are partial where connectors and parts sit at the edge.
- F.Cu pour minimum fill width raised **0.20 → 0.25 mm** after DRC reported a 0.179 mm neck (`connection_width`). HW-16 item 5 asks for no slivers < 0.25 mm. This is a zone property, not a DRC rule; rules unchanged.
- **B.Cu signal routing, Rev A → Rev B (mm):**

| Net | Rev A | Rev B | Note |
|---|---|---|---|
| U5B_INV | 7.9 | **0** | moved to F.Cu (HW-16 "must") |
| SPI1_SCK | 19.0 | 11.7 | two hops (≈6.2 + 5.4 mm); see HW-16 item 4 |
| +5V | 11.3 | 2.0 | now on F.Cu except the hop under +3.3V |
| U5B_OUT | 12.6 | 12.6 | unchanged (east run to R15; "prefer F" not achieved) |
| PA0 | 11.8 | 11.8 | unchanged |
| PF2 | 21.9 | 25.6 | +3.5 mm R20 hop (HW-06), +0.2 other |
| SPI1_MOSI | 10.5 | 17.6 | moved to B.Cu at U2 so +5V could take F.Cu through the power entry |
| PB0 | 3.1 | 13.3 | B.Cu past MOSI / +3.3V feed / +5V (power-entry rework) |
| PB6 / PB7 / PB4 | 9.4 / 7.0 / 6.0 | same | unchanged (low priority) |
| SIN/TRI | 5.7 | 5.7 | kept; does not cut the U5 GND path (see HW-14) |
| VBUS | — | 5.5 | new USB-C pair link (HW-13) |
| +3.3V | — | 4.7 | R11 hop (HW-05) |
| **Total** | **126.2** | **133.1** | |

- Segments > 5 mm remaining (10), with justification: MOSI 8.35 (U1 approach, Rev A path); PB6 6.7, PB7 6.1, PB4 5.75 (LED fan-out, Rev A); U5B_OUT 6.59 (Rev A); PB0 6.4, MOSI ≈ 4.8 (power-entry trade); SCK 6.22 + 5.25 (blocked by +3.3V/+5V at U2 and by PB5/SWCLK at U1); PA0 5.95 + 5.87 (Rev A). Stitching vias were placed beside these, **but the pre-order check found the SCK hops were not flanked** (nearest GND vias 2.65 / 4.53 mm and 1.1 / 2.93 mm); corrected below.
- **Net assessment:** the analog-critical items improved (INV, SCK, +5V, U5 decoupling), but total B.Cu grew by 7 mm because MOSI and PB0 lengthened to make the USB-C power entry routable.

### HW-23: clearance margin report (`phase4/hw23_gaps_before.txt`)
- `tools/gaps.py` lists **18** copper gaps < 0.25 mm (other nets, zones excluded). KiCad DRC confirms all are ≥ 0.20 mm; the four entries the script shows below 0.20 come from its conservative full-rectangle pad model (real pads have rounded corners).
- Breakdown: Rev A fan-outs at U5/U1/C7 pins, and new links squeezed between fine-pitch pads (C5/C6 +3.3V, U1 pin 7, J2 CC pins, PB0 via at C10). **None was nudged**: each needs a pad move or reroute (not "trivial" per HW-23). The 0.20 mm rule is unchanged.

## Phase 4 exit
- **DRC: 0 errors, 0 unconnected, 0 schematic-parity issues** (`phase4/drc_phase4_exit.json`, with `--refill-zones`). Remaining warnings: 7 `lib_footprint_mismatch` (HW-18 + library update) and 52 silkscreen (Phase 5).

## Phase 5: mechanical and silkscreen

### Silkscreen designator cleanup (`tools/ipc_refplace.py`)
- 52 silkscreen warnings after Phase 4 (from the denser Rev B placement). 16 reference designators moved automatically to the nearest spot clear of pads (+0.15), holes, silkscreen graphics, other designators and the edge: C6, C8, C9, C10, C13, C14, D7, F1, R5, R8, R9, R16, R17, R21, RV1, U5.
- **5 designators with no clear spot moved to F.Fab** (shown in assembly drawings, not printed): C5, C12, R7, R22 (dense analog/power area) and H1 (mounting hole). Setting KiCad 10 field visibility through `kipy` had no effect, so a layer move was used.
- Verify: DRC → **0 silkscreen warnings** (apart from the 9 accepted J1 `silk_edge_clearance` exclusions); 0 errors, 0 unconnected, parity 0.

### HW-19 (silkscreen labels) and HW-20 (identification) (`tools/ipc_labels.py`, `phase4/silk_top.png`)
- 24 F.Silkscreen labels, **1.0 mm high, 0.15 mm stroke** (HW-20 minimums), each placed automatically at the nearest spot clear of pads, holes, silkscreen, component bodies (F.Fab) and the edge (0.5 mm):
  - LEDs **SIN / TRI / SQR** (D1–D3), **AMP / FREQ** (D4 / D5);
  - J1 **RST GND CLK DIO 3V3** plus a pin-**1** mark (0.8 mm-wide glyphs to fit the 2.54 mm pitch; height stays 1.0 mm);
  - J3 **OUT / GND** and **≥10kΩ** (G1-A);
  - **WAVE** (SW1), **RESET** (SW2), **MODE** (SW3), **ADJ** (RV1), **5V USB** (J2);
  - **GND DAC SIN SQR** (TP1–TP4, whose names were only on F.Fab);
  - **Rev B 2026-12**.
- The author and "FIGHT ON!" texts are kept, unmoved (no collisions).
- Designators of D1–D5, J1 and SW1–SW3 moved to F.Fab, because the functional labels replace them on silk; all designators remain in the assembly/fab output. AMP was nudged 0.3 mm to clear U4's outline.
- HW-21 fiducials (optional): **not added**. JLCPCB does not require them for this board and there is little free space.
- Verify: DRC → **0 silkscreen warnings**, 0 errors, 0 unconnected, parity 0 (`phase4/drc_after_labels.json`). The silk render was inspected visually.

### HW-18 (PCB): footprint updates from library; 3D models restored; exclusions removed
- Before the update: pad snapshot `phase5/cu_before_libupdate.json`, then **+180° on F1 (90° → −90°), R7 (180° → 0°), C9 (180° → 0°)** over IPC (`work/rot_hw18.json`).
- [HUMAN, done by user] Tools → Update Footprints from Library, all footprints, **only "Reset 3D models"**: 65 processed, no errors. Changed: C3, C5, C8, C10, C12–C14, D6, D7, J2, R5, R8, R11, R16–R22, RV1, SW1, F1, R7, C9 (the IPC-moved parts plus the three flipped footprints).
- [HUMAN, done by user] DRC exclusions: Rev A `lib_footprint_mismatch` exclusions for TH1/F1, R7, C9 **removed**; the 9 J1 silk exclusions kept. No D6/D7/J2 mismatch remained, so no new exclusion was needed.
- Verify (automatic):
  - **all 200 pads identical in absolute position and net** to the pre-rotation snapshot (`phase5/cu_after_libupdate.json`), so the HW-18 flip landed every pad back in place;
  - tracks 320 / vias 101 unchanged;
  - **3D model present on every assembled footprint** (only H1–H4 and TP1–TP4 have none: library and Rev A);
  - **J2 shield pads mechanical again** (4 × `pad_prop_mechanical`);
  - **0 `lib_footprint_mismatch`**; `.kicad_pro` holds only the 9 J1 silk exclusions.
- Side effect: the library update removed KiCad 10's per-footprint `(units …)` pin metadata (all 65). It is not used by DRC or fabrication outputs (parity 0). **Optional [HUMAN] tidy-up:** one F8 restores it ("Update unit metadata").
- F1's designator turned with the 180° rotation and landed on R22; the placer moved it to (144.63, 114.0). F1 kept its 3D model (designator-only updates do not strip models).

### Designators: silkscreen vs F.Fab (user request: silkscreen wherever they fit)
- Each F.Fab designator was re-tried against all pads, holes, outlines, designators and the new labels. **J1, SW1, SW3 returned to silkscreen.**
- **11 remain on F.Fab** (still in assembly/fab drawings) because no spot clears at 1.0 mm text height:

| Designator(s) | Why not on silkscreen |
|---|---|
| C5, C12, R7, R22 | Dense analog/power area (U1-west, U2 VREF, under U5, above the USB-C CC pins); every candidate hits pads, outlines or neighbouring designators |
| D1, D2, D3, D4, D5 | The only clear spots beside the LEDs carry the functional labels SIN/TRI/SQR/AMP/FREQ (HW-19) |
| SW2 | Space around the switch is taken by RESET, R20, C4 and the J1 pin labels |
| H1 | Mounting hole (no assembly role); the space is taken by D6 and the "5V USB" label |

## Phase 5 exit
- **DRC: 0 errors, 0 warnings, 0 unconnected, 0 schematic-parity issues**; only the 9 justified J1 `silk_edge_clearance` exclusions remain (`phase5/drc_phase5_exit.json`). No silk over pads; text ≥ 1.0 mm high, ≥ 0.15 mm stroke for all new labels.

## Phase 6: release package

### VER-01: ERC / DRC / parity / netlist (`release/`)
- ERC **0** (`release/erc.json`). DRC **0 errors, 0 warnings, 0 unconnected, 0 schematic-parity issues**, zones refilled (`release/drc.json`). Only the 9 justified J1 `silk_edge_clearance` exclusions remain; the three Rev A exclusions are gone.
- Netlist vs Rev A baseline: `check_appendix_f.py` → **61 changes, all explained by Appendix F** (+ G3-C connector swap, designator renames); **0 unexplained, 0 missing** (`release/ver01_appendix_f.txt`, `release/ver01_netdiff.txt`). H1–H4 add pinless components only.

### VER-02: JLCPCB BOM (`Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_BOM.csv`, check `release/ver02_bom_check.md`)
- Generated from the schematic (all LCSC/MPN fields populated in HW-22). Columns `Comment,Designator,Footprint,LCSC Part #,Quantity`, grouped by LCSC + footprint (SW1–SW3 merged). TP1–TP4 and H1–H4 excluded (`in_bom no`).
- **36 lines, 57 placements; 18 Extended lines** (Rev A: 25 lines, 10 Extended).
- Every LCSC number matches its MPN and package in the catalog snapshot (2026-10-27).
- **U1 C5456169 is not in the snapshot** (out of stock then): recheck live and pre-order (DOC-03). **RV1 C7262626 stock was 91.**
- Parts cost at 10 boards (snapshot prices): Rev A ≈ USD 3.94 → Rev B ≈ USD 5.78 per board (+1.84, mostly the PTV09A pot), before U1 and JLCPCB setup/Extended fees.

### VER-03: CPL (`Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_CPL.csv`)
- Columns `Designator,Mid X,Mid Y,Layer,Rotation`; **same convention as Rev A** (absolute KiCad coordinates, Y negated; C1 row identical to Rev A); rotations normalised to 0–359.
- **57 rows; every BOM designator appears exactly once** (none missing, none extra). Oriented/polarised parts with their rotations for the VER-06 preview: `release/ver03_cpl_oriented.txt`.
- Full position file also saved as `Manufacturing/Assembly/STM32-Based_Programmable_Waveform_Generator-RevB-all-pos.csv` (VER-05).

### VER-04: Gerbers and drill (`Manufacturing/Gerbers/`, `Manufacturing/JLCPCB/Waveform_Generator_RevB_Gerbers.zip`, `release/ver04_gerber_check.txt`, `release/layer_png/`)
- Exported with the board's **saved plot parameters** (`kicad-cli pcb export gerbers --board-plot-params`): F/B Cu, Mask, Paste, Silkscreen, Edge.Cuts plus job file. These parameters give `.gbr` extensions (`usegerberextensions no`, unchanged since Rev A, whose Protel-named files were produced differently); JLCPCB accepts `.gbr`. Drill: Excellon, mm, **separate PTH/NPTH**, with maps. Zip = 9 Gerbers + 2 drill files + job file. The Rev A Gerber set is replaced in `Manufacturing/Gerbers/` (kept in git history; the Rev A zip stays in `Manufacturing/JLCPCB/`).
- Checks:
  - outline **closed** (4 segments), **62.00 × 48.00 mm**;
  - **PTH 133 = 101 vias + 32 THT pads** (exact match; J2 shield slots as 0.6 mm oval slots);
  - **NPTH 6 = 4 × Ø3.2 (H1–H4) + 2 × Ø0.65 (J2 pegs)**, non-empty as required for G4;
  - **F.Cu pour present** (18 regions); all 9 layers present.
- Per-layer PNGs rendered from KiCad (`gerbv` is not installed) and inspected; silk-on-pad already excluded by DRC.

### VER-05: documentation exports (`Docs/Images/`)
- Schematic PDF + PNG, PCB layout image (F/B Cu + silk + outline), 3D render (top), Rev B position file (`Manufacturing/Assembly/…-RevB-all-pos.csv`). The README's existing image names were refreshed in place.
- 3D render note: J2 (HRO TYPE-C-31-M-12) and RV1 (PTV09A) show no body; their STEP files are not in KiCad 10's bundled 3D library. Render only; no effect on fabrication.

## Phase 7: firmware (`Software/firmware/`)

Ground-up rewrite as a CMake project; the Rev A `Software/main.c` is left untouched for reference.
FW-01…FW-11 are implemented in one new `main.c`/`stm32c0xx_it.c`, so they are committed together (deviation from one-fix-per-commit; mapping below).

### FW-00: buildable project
- Vendored STM32CubeC0 HAL (stm32c0xx-hal-driver 50844c4), CMSIS device C0 (dba6cf8: header, `system_stm32c0xx.c`, gcc `startup_stm32c031xx.s`), CMSIS core (1f0cb46). See `Drivers/VERSIONS.md`; licences kept.
- `CMakeLists.txt` + `cmake/arm-none-eabi.cmake`, linker script `STM32C031K6TX_FLASH.ld` (32 KB / 12 KB, symbols match ST startup), `stm32c0xx_hal_conf.h` from the template with unused modules disabled.
- Pin map per plan §6 FW-00. SPI1 AF numbers (PA7 MOSI, PB3 SCK = AF0) taken from ST's STM32_open_pin_data (`STM32C031K(4-6)Tx`, GPIO IP `STM32C0xx_453_gpio_v1_0`).
- App sources build with `-Wall -Wextra -Werror`.

### FW-01…FW-11 (function → fix)
| Fix | Where | What |
|---|---|---|
| FW-01 | `SystemClock_Config` | HSI48 ÷1 = 48 MHz, HCLK/PCLK ÷1, `FLASH_LATENCY_1`. Flash latency is set **before** `HAL_RCC_OscConfig` (STM32CubeC0 v1.3.1 release-note HardFault limitation). No PLL / voltage scaling. |
| FW-02 | `TimerClock_Hz` | PCLK1 at run time, ×2 if the APB prescaler ≠ 1. No TIM14. |
| FW-03 | `MX_SPI1_Init` | ÷4 = 12 MHz, 16-bit, mode 0,0, `__HAL_SPI_ENABLE` once. |
| FW-04 | `TIM16_IRQHandler`, `SampleTimer_Start` | Plan ISR verbatim (register only), NVIC priority 0, ARPE. `tools/check_isr.sh` = source + disassembly check. |
| FW-05 | `GeneratorFrequency_Update` | No accumulator/counter reset; `ARR = ticks − 1` (preloaded); increment from actual `clk/ticks`, set in a critical section. **Addition:** square uses a power-of-two samples/cycle with an exact increment 2³²/n, so edges never jitter by one sample (a 2-sample/cycle DDS with an inexact increment drops half-periods, e.g. 7 kHz). Square frequency error ≤ 0.041 % (tick rounding), modelled 1 Hz–20 kHz; sine/triangle exact to the DDS resolution. |
| FW-06 | `Button_Pressed` | Plan state machine (5 ms press / 30 ms release), polled; PA8/PA9 inputs with pull-up, no EXTI. |
| FW-07 | `UserInterface_Process`, `AdcForCurrentValue` | Pickup: ±64 counts or sign change of `adc − target`; mode LED blinks at 4 Hz until pickup; `previous_adc = 0xFFFF` on mode change removed. |
| FW-08 | `DAC_MAX_AMPLITUDE` | 124 (codes 4…252); pot scaled to it. G1-B would be 116 (not used, G1 = A). |
| FW-09 | `MAX_*_FREQUENCY_HZ` | 20 kHz for all waveforms, 1 Hz minimum. |
| FW-10 | — | No USART2, T_NRST EXTI or LD3; nothing touches PA2, PA3, PF2 or PA14. |
| FW-11 | `MX_GPIO_Init`, `main`, `OutputRouting_Update` | ODR written before pins become outputs: PB0 high, PB9 high, PB5 low, LEDs off (no blanket reset). Start order: DAC mid-scale → routing → LEDs → TIM16. Make-before-break mute switching. |

### Firmware verify (arm-none-eabi-gcc 15.3.1, Arm GNU Toolchain 15.3.Rel2; CMake 4.5.1; Ninja 1.13.2; `-Os`)
- **Build: 0 errors, 0 warnings in application code** (`-Wall -Wextra -Werror`). 3 warnings remain in unmodified vendored ST code (`-Wunused-parameter`: `hal_pwr.c` ×2, `hal_flash_ex.c` ×1). No linker warnings.
- Fixes the real compiler required:
  - FW-07 code: `-Wsign-compare` in the pot-change test (`uint16_t` difference promotes to `int`); now an explicit `uint32_t` difference. clang's syntax pre-check had not flagged it.
  - FW-00 link: newlib's `crt0.o` pulled in `exit()` → stdio → `_write/_read/_lseek/_close` "not implemented" warnings. Linked with `-nostartfiles` (ST's `Reset_Handler` is the entry) plus an empty `_init()` in `Core/Src/crt_glue.c` for `__libc_init_array`. Saved 336 B RAM.
- **Memory:** FLASH **20 788 B / 32 KB (63.4 %)**, RAM **2 488 B / 12 KB (20.3 %)** including the 0x200 heap + 0x400 stack reservation. About 10 KB of flash is soft-float `sinf/powf/logf` (only used outside the ISR).
- **ISR static check** (`tools/check_isr.sh`): source has no `HAL_` identifier; disassembly of `TIM16_IRQHandler` has **49 instructions, no `bl`/`blx`**. Vector slot 16+21 = `0x080009F5` (the handler, Thumb bit set).
- **ISR timing estimate** (disassembly, prefetch on, 1 WS): ≈ 135–140 cycles ≈ 2.8–2.9 µs including exception entry/exit (≈ 2.3 µs handler body; /CS low ≈ 1.5 µs). ≈ 57 % CPU at 200 kS/s. At the edge of the plan's < 2.5 µs target: **measure in VER-08** (PB0 /CS period and width on a scope).

## Phase 8: documentation

### DOC-01: README (`README.md`)
- Status badge "Rev B pre-production". Protection sentence now states what exists (F1 250 mA polyfuse, D6 SMF6.0A VBUS TVS, D7 SMF5.0CA output TVS); "robust power protection" removed.
- Overview: USB-C → F1/D6 → LDL1117S33R; RC filter (63 kHz) + TLV2372 + mute MOSFETs, 10 µF AC coupling; SW1/SW3/SW2 roles and LED names; PTV09A pot.
- Specifications per plan: 1 Hz–20 kHz (all waveforms), ≈ ±1 % (internal oscillator), 0–3.0 Vpp into ≥ 10 kΩ (G1-A), square edges ≈ 6 µs, AC-coupled 49.9 Ω / not for 50 Ω, ≈ 10 s DC settling (R9·C2), −1.5 V dip at power-off, 62 × 48 mm with 4 × M3 NPTH. Current: "Rev B: to be measured" (Rev A 28/45 mA not carried over: LED current and regulator changed).
- Results: Rev A table (0.72 % THD, 12/14 ns, ±1.2 %) replaced by "Rev B: to be measured" with the reason.
- Software/Programming: the FW-00 CMake project (build, flash with STM32_Programmer_CLI, option-byte check). Tech-stack badge CubeIDE → STM32CubeC0 HAL + CMake. Repository tree updated (RevB, firmware, `.gbr` Gerbers). Licence note for the vendored ST/Arm sources.
- All relative links checked: none broken.

### DOC-02: changelog, title block, silk
- Schematic title block already rev B / 2026-12-05 (HW-22); silk "Rev B 2026-12" already on the board (HW-20).
- **PCB title block was still rev A / 2026-07-25**: set to **B / 2026-12-06** over IPC (`set_title_block_info`, board saved by KiCad). Only the 2 title-block lines change in `.kicad_pcb`.
- Because KiCad writes the revision into Gerber X2 `TF.ProjectId` and the job file, the VER-04 set was re-exported with the same commands (`--board-plot-params`; drill excellon/mm/separate PTH-NPTH, with Gerber X2 maps) and re-zipped (same 12 files). Diff against the VER-04 set: only `TF.ProjectId …,A` → `…,B`, `"Revision": "B"` and creation timestamps.
- DRC with parity and zone refill after the save: 0 violations, 0 unconnected, 0 parity.
- Gate table: G2 row corrected to the approved part (PTV09A-4025F-B103, C7262626).

### DOC-03: manufacturing section (`README.md`)
- Rev B file table; Rev A JLCPCB files marked "reference, do not order".
- JLCPCB steps with the Rev B zip/BOM/CPL and a per-part rotation/polarity checklist (U1, U2, U5, U4, Q3/Q4, D1–D5, D6, D7, C8, J2, RV1, F1) = VER-06 list.
- Pre-order note: U1 C5456169 not in JLCPCB assembly stock in the 2026-10-27 snapshot; recheck live stock (RV1 low). J2 (HRO TYPE-C-31-M-12, C165948) replaces the Rev A Amphenol connector that needed pre-ordering.
- Through-hole parts: J1, J3, SW1–SW3, RV1 (J2 SMT with THT shell legs); TP1–TP4 not assembled; H1–H4 NPTH.

## Pre-order checks (user request, 2026-12-06)

Tools: `tools/gnd_path.py` (rasterised 0.05 mm shortest GND copper path on one layer: zone fill + GND tracks/pads/vias; read-only IPC) and `tools/sck_check.py` (SCK B.Cu hops vs analog courtyards and flanking GND vias).

### Check 1: U5 decoupling return (HW-14), accepted as-is by the user
- **No F.Cu copper path** from C11.2 (GND) to U5 pin 4. C11.2's F.Cu pour pocket is enclosed by the U5B_OUT run (north) and the +5V traces (U5.8 → C11.1, and the C11.1 drop at x 140.2). A top-layer GND trace would have to cross both.
- Actual return: C11.2 → F.Cu 1.6 mm → via (143.7, 98.75) → **B.Cu pour, unbroken**, 11.9 mm straight (12.9 mm on the 8-connected grid, which overstates by ≤ 8 %) → via (133.1, 93.3) → F.Cu 0.95 mm → U5.4. **≈ 14.5 mm in total.** The only B.Cu trace nearby (SIN/TRI at x 139.85, y 90.0–95.5) ends ≈ 1.3 mm north of the via-to-via line.
- Why ~6 mm is not reachable by a trace or via move: U5 pins 4 (GND) and 8 (+5V) are on opposite corners of the SOIC-8, 6.25 mm apart, and C11's GND pad faces away from U5. Moving C11's via toward U5 saves ≤ 1 mm. A real fix needs C11 relocated/rotated and +5V/U5B_OUT rerouted.
- **Decision (user): accept and document.** The return runs over a solid plane 1.6 mm below U5; at the TLV2372's 3 MHz GBW this is low risk. No change made.

### Check 2: SPI1_SCK B.Cu hops (HW-16)
- Hop 1: 5.46 mm at y 103.25 (x 148.4–153.8). Hop 2: 6.22 mm, diagonal (136.6, 107.65) → (141.0, 103.25).
- **Not under or beside the analog parts.** Nearest analog courtyards (F.CrtYd bounding box): hop 1: Q4 4.46 mm, C1 6.98 mm, R1 7.68 mm, everything else further; hop 2: **C14 1.36 mm**, R7 3.83 mm, U5 4.47 mm, R8 5.28 mm, everything else further. No hop crosses a courtyard.
- **Flanking was missing.** Fix (`phase4/plan_sck_stitch.json`; clearance-checked; one IPC commit; zones refilled; saved by KiCad):
  - hop 1: new GND via **(151.1, 102.5)**, 0.75 mm north of the hop's midpoint. The **south side cannot take a via**: U1's pin row is ≈ 0.9 mm from the hop and a via needs 1.0 mm (0.6 + 2 × 0.2). A 0.1 mm-step grid search found no clean spot on that side along the span. Accepted: that side is U1's pins, not the analog area.
  - hop 2: new GND via **(139.36, 105.96)**, 0.76 mm from the hop's midpoint (≥ 0.29 mm from other-net copper), opposite U2.5's existing GND via (1.1 mm). Hop 2 is now flanked on both sides.
- DRC (`release/drc_preorder.json`, `--schematic-parity --refill-zones`): **0 errors, 0 warnings, 0 unconnected, 0 parity**; only the 9 J1 `silk_edge_clearance` exclusions.
- Re-exported with the VER-04/VER-05 commands: Gerbers, drill (+ maps), `Waveform_Generator_RevB_Gerbers.zip` (12 files, revision B), layout PNG, 3D render. Drill: **PTH 135 = 103 vias + 32 THT pads**; NPTH 6 (unchanged).

## Datasheet review (user, 2026-12-06: `ptv09.pdf`, `DS_ldl1117.pdf`)

### HW-01: closed (LDL1117 output stability)
- User review of the ST LDL1117 datasheet, Fig. 20/21 (p. 12): stable for C_OUT 1–22 µF (5 V) / 3.3–22 µF (1.2 V), ESR ≈ 0.01–10 Ω at 100 kHz. Pinout per Table 1 (GND 1, VOUT 2, VIN 3, tab = VOUT) confirms the drop-in for the LM1117 symbol/footprint.
- +3.3V ceramic, nominal: C6 10 µF + C7 10 µF + C5 100 nF + C10 100 nF + C12 100 nF = **20.3 µF**, inside the characterised region (C13 is on PF2, C11 on +5V; not counted).
- **Rule: do not add more ceramic capacitance to +3.3V.** It is already near the 22 µF characterised limit.

### HW-12: RV1 rotation, footprint, taper
- **Rotation:** PTV09 taper charts (p. 4): the terminal 1–2 voltage rises with rotation from full CCW, so pin 3 is the CW end. On this board pin 1 = +3.3V and pin 3 = GND, so clockwise *decreased* the reading. Fixed in firmware at the single point where the averaged value is produced: `ADC_ReadFiltered()` returns `ADC_FULL_SCALE − average` (no underflow: average ≤ 4095). FW-07 pickup (`AdcForCurrentValue`) and both mappings use that value, so they follow automatically. README and firmware README: "clockwise = increase".
  - Rebuild: 0 app warnings; FLASH 20 784 B (63.4 %), RAM 2 488 B (20.3 %); `check_isr.sh` PASS (49 instructions, no bl/blx).
- **Footprint (PTV09A-4025F-B103 = config 4 Horizontal/Rear Mount bushingless, no detent, 25 mm flat insulated shaft, B taper, 10 kΩ)** vs the datasheet "Recommended PCB layout (Horizontal/Rear Mount)" and KiCad `Potentiometer_Bourns_PTV09A-1_Single_Vertical`:

| Feature | Datasheet | KiCad footprint | Result |
|---|---|---|---|
| Pin holes | 3 × Ø1.0 (+0.2) | 3 × Ø1.0 drill, Ø1.8 pad | ✓ |
| Pin pitch | 2.5 mm (5.0 mm pin 1–3) | 2.5 mm (0 / −2.5 / −5.0) | ✓ |
| Pin row → tab line | 7.0 mm | 7.0 mm | ✓ |
| Tabs centred on pin 2 | yes | yes (−6.9 / +1.9 about −2.5) | ✓ |
| Tab spacing | 10.6 mm **outside-to-outside** across 1.8 mm slots → **8.8 mm c-c** | 8.8 mm c-c | ✓ |
| Tab holes | 1.8 × 2.2 (+0.2) slots | round Ø2.2 plated, Ø4.4 pad | Deviation, accepted: JLCPCB plates only round/oval holes, and a plated slot must be ≥ 2 × its width long, so 1.8 × 2.2 can't be made as drawn |

  - The 10.6 dimension's extension lines sit on the slots' outer edges (the left one is the line the 1.8 dimension starts from): 10.6 − 1.8 = 8.8 mm c-c (user reading). The Alps RK09K (same 10.6/1.8/2.1/7.0 layout) is 8.8 mm c-c in KiCad's library as well. The 11.4 mm front-view figure is across the frame lugs on the body, not at the board surface.
  - **Tiebreaker, LCSC's own footprint for C7262626** (easyeda2kicad 1.0.1, throwaway venv, not added to the project; LCSC reuses `SW-TH_PTV09A-4015F-B502`): bracket holes **8.6 mm c-c**, oval plated drill 2.0 × 2.2 mm, pads 2.8 × 3.0 mm; pin row → bracket line **7.0 mm**; pins 2.5 mm pitch, Ø1.3 drill. That is ≈ 8.8 mm, not 10.6 mm. KiCad's round Ø2.2 holes at 8.8 mm sit 0.1 mm per side outward of LCSC's ovals, within the hole. **Decision (user rule): keep the KiCad footprint; RV1 not moved.**
  - An AI-generated Flux audit of PTV09A-4020F-A103 read 10.6 mm as centre-to-centre; superseded by the dimension-line reading and LCSC's footprint.
- **Taper:** "B" is Bourns' B series (linear family, symmetric about 50 %, datasheet p. 4). The LCSC product page for C7262626 does **not list a taper attribute** (Resistance 10 kΩ, ±20 %, 50 mW, 1 turn, 20 V only). **Not confirmed as "Linear" on LCSC**: open item for the user (supplier confirmation or a check on receipt).

### HW-24 (new, from the datasheet review): LDL1117 input capacitor C15
- ST LDL1117 datasheet §6.2: ≥ 1 µF input capacitance "as close as possible to the input pin". C8 (4.7 µF tantalum, ≈ 4 Ω ESR) is ≈ 1 cm away.
- **Schematic:** C15 `Device:C`, 1u, `Capacitor_SMD:C_0805_2012Metric`, LCSC **C28323** (Samsung CL21B105KBFNNNE, 1 µF **50 V X7R** 0805, **Basic**, snapshot stock 2 117 383; the only Basic 1 µF X7R ≥ 25 V in 0603/0805 in the catalog; user-approved). Placed left of C8 in the regulator block with +5V / GND power symbols on its pins (no new wires).
- Verify: ERC **0**. Netlist: C15.1 = +5V, C15.2 = GND (the only pin changes). `check_appendix_f.py` (C15 registered as a user-requested addition): **63 explained / 0 unexplained / 0 missing**.
- **F8 incident (HW-24), 2026-12-06:** KiCad held a stale in-memory schematic (loaded 2026-12-05 23:15; IPC kept reporting a schematic document open after the editor window was closed). The first F8 therefore saw no C15. On the KiCad restart, that stale copy was written over the file at 14:01:56, removing only C15/#PWR056/#PWR057. Recovery with KiCad fully closed (no process, no lock files): schematic restored from `aa9fcff`; ERC 0, C15 on +5V/GND, Appendix F 63/0/0. **Lesson: the schematic is edited on disk only with KiCad fully quit (no `.kicad_sch.lck`), not just the Schematic Editor window closed.**
- That F8 also applied the optional HW-18 "Update unit metadata" (the `(units …)` blocks are back on all 65 footprints) and regenerated footprint field UUIDs. No geometry, net or footprint changes (diff-checked). Committed on its own.
- **Placement (user decision: swap C7 and C15).** No spot near U4 met "C15 pads ≤ 2 mm from pins 3 and 1": U4's pins face north, and pin 2's +3.3V trace runs up between pin 3 and pin 1 into C7 (1206), which filled the space above the pins. The J2/U4 courtyard gap west of pin 3 is 0.73 mm, the band north of U4 is 0.45 mm, and the only free 0805-sized spot was a 3.6 × 3.1 mm pocket east of C7.
  - **C7 → 0805** (`Capacitor_SMD:C_0805_2012Metric`, LCSC **C15850**, Samsung CL21A106KAYNNNE, 10 µF 25 V X5R, **Basic**, the same part as C6), moved into the east pocket between U4 pins 2 and 1. +3.3V nominal ceramic is unchanged at 20.3 µF (HW-01 rule respected).
  - **C15** goes in C7's old place, directly above U4 pin 3.
  - Schematic: C7's footprint, LCSC, MPN and datasheet fields only. ERC 0; Appendix F 63/0/0; links complete.
  - Layout plan `phase4/plan_hw24_c15_c7.json`, clearance- and courtyard-checked clean before any change:
    - C15 (146.7, 116.2) 0°: +5V pad → U4.3, straight down; GND pad → new via (147.65, 114.95).
    - C7 (151.0, 116.4) 0°: +3.3V pad ← U4.2 (up, then east); GND pad → U4.1, plus a via (152.25, 117.55).
    - The x 145.0 +3.3V feed to C5/U1 is cut at y 114.9 → via → **4.3 mm B.Cu hop** → via on U4.2's trace (148.7, 117.0).
    - Removed: old C7 +3.3V jog, old C7.2 GND run and its via (150.95, 116.0).
- **PCB (after the user's F8 "Change C7 footprint" and the C15/C7 placement via the Properties dialog, which keeps 3D models):**
  - Placement verified over IPC: C15 (146.7, 116.2) 0°, pads +5V 145.75 / GND 147.65; C7 (151.0, 116.4) 0°, pads +3.3V 150.05 / GND 151.95; both have their 3D models and the correct LCSC numbers.
  - Copper plan `phase4/plan_hw24_c15_c7.json` re-checked on the live snapshot (all 9 deletions present, clean), applied in one IPC commit (deleted 9, created 9 segments + 4 vias), zones refilled, saved by KiCad.
  - Distances (pad-edge gaps): **C15.1 (+5V) → U4 pin 3: 0.92 mm ✓**; C15.2 (GND) → its via: 0.53 mm from the pad edge to the via centre (≤ 1 mm ✓); C15.2 → U4 pin 1: 2.29 mm, because C7 sits between them (the GND return is via → plane → U4.1's via). C7: 0.73 mm to pin 2, 0.72 mm to pin 1.
  - +3.3V feed to C5/U1 (HW-17 path) now includes a 4.3 mm B.Cu hop, 0.5 mm wide, 2 vias. Clear of the PB0/MOSI B.Cu runs.
  - Designators: C15 → (146.7, 114.2) and F1 → (141.8, 111.52, 90°) on silkscreen. **C7 and R6 → F.Fab**: `ipc_refplace.py` found no clear 1.0 mm spot (the east pocket and the U1/D4 area are full of pads, PB0 copper and other text).
- **DRC** (`release/drc_hw24.json`, `--schematic-parity --refill-zones`): **0 errors, 0 warnings, 0 unconnected, 0 parity**; only the 9 J1 `silk_edge_clearance` exclusions.
- **VBUS/+5V capacitance budget:** the +5V net holds C8 4.7 µF + C15 1 µF + C11 0.1 µF = 5.8 µF nominal; with +10 % tolerance on each, **6.38 µF ≤ 10 µF** (USB 2.0). VBUS before F1 has no capacitors.
- **Release outputs** regenerated with the new `tools/release_outputs.sh`, which records the VER-02…05 commands:
  - BOM: **37 lines / 58 placements**. C7 joins C6 on C15850; C15 is a new line on C28323; C2 stays alone on C9807. Parts ≈ USD 5.85 per board at 10 boards.
  - CPL: 58 rows = BOM designators.
  - Gerbers revision B, zip 12 files. Drill **PTH 138 = 106 vias + 32 THT pads**, NPTH 6.
  - Position file, layout PNG, 3D render, schematic PDF/PNG.

### HW-12: taper closed (user, 2026-12-06)
- RV1 PTV09A-4025F-B103 is **linear**. Distributor listings for the exact part number: **RS Components stock no. 181-4488** (Electrical Taper = Linear) and **Farnell/element14 order code 2519597** (Track Taper = Linear). Bourns' datasheet numbers every B-series curve (B0–B5), and the bare "B" in this part number isn't decoded there, so these listings are the confirmation. LCSC (C7262626) lists no taper. HW-12 is fully closed.

### HW-24a: KiCad-normalised schematic formatting (no content change; user-approved, 2026-12-06)
- On quitting KiCad before the final pre-order pass, KiCad rewrote the schematic at 21:05:10 even though "Don't Save" was chosen. It re-serialised the MCP-written C15, #PWR056 and #PWR057 blocks in its own tab-indented format and order (+258 / −208 lines).
- Checked against `896a49a`:
  - pin → net map and components (ref, value, footprint, all fields) identical;
  - 123 placed symbols, same UUIDs, 0 with any change in library, position, reference or properties;
  - wires 187, junctions 31, labels 7, no-connects 20, text 15 unchanged.
- Committed so the stored file matches what KiCad writes, which should stop the recurring rewrite.

## Final pre-order pass (2026-12-07)
- Steps 0–4 pass: ERC 0/0; DRC 0 errors, 0 warnings, 0 unconnected, 0 parity (9 J1 exclusions); Appendix F 63/0/0; release files equal the board (BOM/CPL byte-identical); 37 lines / 58 placements; MPNs match. Rev A JLCPCB files archived (`c6b91e1`).
- Step 5 live stock (`release/stock_preorder.md`, LCSC + JLCPCB public data, no login): every line OK except **RV1 C7262626 = 19** (LCSC and JLCPCB), under the 50 floor for through-hole parts. **Accepted by the user as a documented risk**: ordering immediately, parts reserved at payment, 5 boards need ≈ 6. Fallback in `UPLOAD_CHECKLIST.md`: if the BOM page can't cover the assembly quantity, mark RV1 "do not place" and hand-solder a PTV09A-4025F-B103 from RS, Farnell/element14 or Digi-Key.
- U1 C5456169 is now in JLCPCB's own stock (908; LCSC 863), so pre-order U1 only if the BOM page shows it short.
