# Rev B: JLCPCB order sheet

Board: STM32-Based Programmable Waveform Generator, **Rev B** (branch `rev-b`, tag `rev-b-order1`). Upload only the three files below from this folder.
**Save to cart. Don't pay until the preview checks out (§3) and every BOM line is matched with stock.**

## Upload files (verify before uploading: `shasum -a 256 <file>`)

| Step | File | SHA-256 |
|---|---|---|
| §1 PCB | `Waveform_Generator_RevB_Gerbers.zip` | `1545e1dcaa5934772a8e4b92d2e0e0f5b0704d19d680b581e9d9f992e8c1f4d9` |
| §2 Assembly: BOM | `Waveform_Generator_RevB_JLCPCB_BOM.csv` | `8763ff69e7210ee10445c4082fd894d07b9f914a091f050f9788d6a51c91eb6f` |
| §2 Assembly: CPL | `Waveform_Generator_RevB_JLCPCB_CPL.csv` | `49445cf22a4501a9f79e3fd712c29eb3fe618163ed500938759864ed5ffedc5e` |

Rev A files are in `RevA_archive/`: **do not upload them.**

## 0. Stock (live check 2026-12-07 05:09 UTC; full table: `Hardware/RevB/release/stock_preorder.md`)

| Part | LCSC | LCSC / JLCPCB stock | Action |
|---|---|---|---|
| RV1 PTV09A-4025F-B103 | C7262626 | **19 / 19** | **Accepted risk.** Parts are reserved at payment, so order promptly. **Fallback:** if the BOM page can't cover your assembly quantity, mark RV1 **"do not place"** and hand-solder a PTV09A-4025F-B103 bought from RS (181-4488), Farnell/element14 (2519597) or Digi-Key. |
| U1 STM32C031K6T6 | C5456169 | 863 / **908** | Now in JLCPCB's own stock. **Pre-order only if the BOM page shows it short**: Parts Manager / "Order Parts" → C5456169 → quantity = **assembly quantity + 2 spares** → wait until it shows in your private library (menu names may differ). |
| All other 35 lines | | ≥ 1 068 each | none |

## 1. PCB order (Order now → Add Gerber file)

1. Upload **`Waveform_Generator_RevB_Gerbers.zip`**. JLCPCB must detect **2 layers, 62 × 48 mm**; if it doesn't, stop.
2. Settings:

| Setting | Value |
|---|---|
| Layers / material | 2 / FR-4 |
| Thickness | 1.6 mm |
| Outer copper | 1 oz |
| Surface finish | **HASL lead-free** |
| Solder mask / silkscreen | **green** / white |
| PCB quantity | **5** |
| Tooling holes, panel rails, order-number marking | JLCPCB defaults, unless the site asks |

(Design minimums 0.2 / 0.2 mm track/space and 0.3 / 0.6 mm via are within JLCPCB's standard 2-layer process.)

## 2. Assembly (PCB Assembly toggle)

3. **PCB Assembly: on.** Assembly side **top only** (all 58 parts are on the top). Assembly quantity: **my choice: 2 or 5**.
   - **PCBA type: try Economic first.** If Economic refuses the through-hole parts (RV1, SW1–SW3, J1, J3), switch to **Standard**.
   - **"Confirm Parts Placement" = Yes** if offered.
4. Upload **`Waveform_Generator_RevB_JLCPCB_BOM.csv`** and **`Waveform_Generator_RevB_JLCPCB_CPL.csv`** → Process BOM & CPL.
   - Expect **37 lines, 58 parts**, every line matched and **in stock for your assembly quantity**. Parts ≈ USD 5.85 per board before fees. TP1–TP4 and H1–H4 aren't in the files.
   - If any line is short, apply §0: RV1 → "do not place" + hand-solder; U1 → pre-order. Anything else short: stop; don't substitute without a review.
   - J2 is SMT with through-hole shell legs.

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

1. All §3 rows pass and every BOM line is matched with stock → **save to cart. Don't pay yet.**
2. Send a screenshot of the placement preview to your reviewer.
3. Pay.
4. After the boards arrive: **VER-07** (read the option bytes, check NRST_MODE; then flash `Hardware/RevB/release/firmware/waveform_generator.hex`, SHA-256 in `SHA256SUMS`) and **VER-08** (bring-up, plan Appendix G).
