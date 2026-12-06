# Rev B changelog

Branch `rev-b`. One entry per fix ID: what changed, files touched, verification evidence.
Plan: `REV_B_FIX_PLAN.md`. Baseline: `Hardware/RevB/baseline/SUMMARY.md`.

## Phase 1: gate decisions (2026-12-05)

| Gate | Decision | Notes |
|---|---|---|
| G1 Output load | **A**, high-impedance output | Spec/silk "OUT ≥10 kΩ". No 50 Ω drive (documented, not fixed). |
| G2 Front-panel pot | **A**, Bourns PTV09A-4020F-B103 (C5848782) | Footprint to be verified against the datasheet. |
| G3 USB connector | **C**, USB-C with through-hole shell legs, R21/R22 5.1 kΩ CC pull-downs, D6 | **User approval required** of the exact part (MPN, LCSC, stock, Basic/Extended) and footprint before placement. |
| G4 Mounting holes | **B**, outline +5 mm left and right (62 × 48 mm), 4 × M3 | Holes **non-plated** (NPTH). |
| G5 Reset pull-up | **A**, R20 2.7 kΩ PF2 → +3.3V | |
| G6 LED current | **A**, R6, R10, R12–R14 → 1 kΩ | |

Further decisions:
- **D6 = SMF6.0A** (VRWM 6 V) instead of SMF5.0A; LCSC part to be looked up and verified.
- **Keep the 11 pre-existing `silk_edge_clearance` DRC exclusions** (J1 × 9, J2 × 2). Justification: J1 is a right-angle header and J2 an edge-mount USB receptacle; both are deliberately placed at the board edge, so their footprint courtyard/silk outlines cross Edge.Cuts by design. The silk crossing the edge is clipped off by the fab and has no electrical effect. (The J2 exclusions are revisited when J2 is replaced under HW-13.)
- **HW-22 extension:** copy every LCSC number from `Manufacturing/JLCPCB/Waveform_Generator_JLCPCB_BOM.csv` into each schematic symbol's `LCSC` field (Rev A schematic fields are empty), so the VER-02 BOM is generated from the schematic.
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
