# Rev B: JLCPCB upload checklist

Board: STM32-Based Programmable Waveform Generator, **Rev B** (branch `rev-b`). Files are in this folder.
**Save to cart. Don't pay until every preview check below passes.**

## 0. Before you start: check live stock (catalog snapshot was 2026-10-27)

| Check | Part | LCSC |
|---|---|---|
| **Pre-order if not in assembly stock** | U1 STM32C031K6T6 | C5456169 (wasn't in the snapshot) |
| Low stock (91) | RV1 Bourns PTV09A-4025F-B103 | C7262626 |
| Low stock | U2 MCP4901 (1 090), F1 polyfuse (6 230), SW1–SW3 B3F-1000 (7 121), R7 7.87 kΩ (10 024) | C623655, C99561, C93157, C17810 |
| Other Extended lines | C1, C2, C8, C14, D6, D7, J1, J2, J3, Q3/Q4, R2, U4, U5 | see `Hardware/RevB/release/ver02_bom_check.md` |

**U1 pre-order** (a separate parts purchase, your decision): jlcpcb.com → Parts Manager (or "Order Parts") → search **C5456169** → order (number of boards + a few spare) → wait until it shows in **My Parts** / your private library. JLCPCB then uses it for C5456169 in the BOM step. The exact menu names may differ on the live site.

## 1. PCB order (Order now → Add Gerber file)

1. Upload **`Waveform_Generator_RevB_Gerbers.zip`**. JLCPCB should detect **2 layers, 62 × 48 mm**. If it doesn't, stop.
2. Settings:

| Setting | Value | Source |
|---|---|---|
| Layers | 2 | board / plan |
| Dimensions | 62 × 48 mm | board outline |
| Thickness | 1.6 mm | board stack-up / plan |
| Material | FR-4 | board stack-up |
| Outer copper | 1 oz (35 µm) | board stack-up |
| Min track / spacing, vias | 0.2 / 0.2 mm, 0.3 drill / 0.6 pad | design rules (within standard capability) |
| Surface finish | HASL (lead-free) or ENIG | **my choice** |
| Solder mask / silk colour | green / white | **my choice** |
| Quantity | ___ | **my choice** |
| Remove order number | — | **my choice** |

## 2. Assembly (PCB Assembly toggle)

3. **PCB Assembly: on → Assemble top side** (all 58 parts are on the top) → Confirm. Assembly type (Economic/Standard) and quantity: **my choice**.
4. Upload **`Waveform_Generator_RevB_JLCPCB_BOM.csv`** (BOM) and **`Waveform_Generator_RevB_JLCPCB_CPL.csv`** (CPL) → Process BOM & CPL.
   - Expect **37 lines, 58 parts**, every line matched; parts ≈ USD 5.85 per board before fees. TP1–TP4 and H1–H4 aren't in the files.
   - Through-hole parts (J1, J3, SW1–SW3, RV1): keep JLCPCB THT assembly or deselect them to hand-solder (**my choice**). J2 is SMT with through-hole shell legs.

## 3. Placement preview (VER-06): every row must pass

Directions are as seen in the preview with the board's top edge (the J1 SWD header) at the top. The CPL contains **no rotation corrections**; it is the raw KiCad rotation. If a part is wrong, rotate it in JLCPCB's preview editor and write the offset into `Hardware/RevB/CHANGELOG.md`.

| Part | CPL rot. | Correct preview |
|---|---|---|
| U1 LQFP-32 | 0 | pin-1 dot at the **top-left** corner |
| U2 MCP4901 SOIC-8 | 90 | pin-1 dot at the **bottom-left** corner (pins on the top and bottom sides) |
| U5 TLV2372 SOIC-8 | 270 | pin-1 dot at the **top-right** corner (pins on the top and bottom sides) |
| U4 LDL1117 SOT-223 | 270 | big **tab toward the bottom edge**, 3 small pins on top; pin 1 (GND) is the right one |
| Q3 SOT-23 | 180 | single lead (drain) on the **left**, two leads on the right |
| Q4 SOT-23 | 90 | single lead (drain) **up**, two leads down |
| D1, D2, D3 LEDs | 180 | cathode mark on the **right** |
| D4, D5 LEDs | 90 | cathode mark **down** (toward the bottom edge) |
| D6 SMF6.0A | 90 | cathode band **down**, toward J2/VBUS |
| D7 SMF5.0CA | 270 | bidirectional: either way is fine |
| C8 tantalum | 180 | **+ band on the right** (+5V side) |
| J2 USB-C | 0 | opening facing the **bottom edge**, pin row toward the board centre |
| RV1 PTV09A | 0 | pin column on the **left**, mounting tabs 7 mm to its right; in the 3D preview the **shaft points straight up** from the board (top adjustment) |

**Watch most closely:** the packages whose zero-orientation commonly differs between KiCad and JLCPCB's library are SOT-223 (U4), SOT-23 (Q3/Q4), SOD-123F (D6), tantalum (C8), LEDs, and USB-C (J2). These offsets can't be verified offline; the preview decides.

## 4. Finish

- All rows pass? → **Save to cart. Don't pay** until you have also re-checked stock (§0) and the totals.
- After the boards arrive: VER-07 (read the option bytes, check NRST_MODE) and VER-08 (bring-up, plan Appendix G).
