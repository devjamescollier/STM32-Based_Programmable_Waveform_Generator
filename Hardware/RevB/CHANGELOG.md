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
