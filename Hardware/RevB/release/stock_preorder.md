# Live stock, final pre-order pass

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
