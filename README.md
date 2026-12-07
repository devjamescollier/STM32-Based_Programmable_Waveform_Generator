# STM32-Based Programmable Waveform Generator
![Status](https://img.shields.io/badge/status-Rev%20B%20pre--production-orange.svg)
[![Hardware License: CERN-OHL-P-2.0](https://img.shields.io/badge/Hardware%20License-CERN--OHL--P--2.0-blue.svg)](LICENSE)
[![Firmware License: MIT](https://img.shields.io/badge/Firmware%20License-MIT-yellow.svg)](Software/LICENSE)
[![KiCad](https://img.shields.io/badge/KiCad-10.0.5-blue.svg)](https://www.kicad.org/)

USB-powered programmable function generator built around an STM32C031K6T6 microcontroller and MCP4901 DAC. Generates clean sine, triangle, and square waveforms with amplitude control via potentiometer, mode selection via buttons, and visual feedback through status/signal LEDs.

Designed for lab and bench use with an SWD programming header and test points. Protection: a 250 mA resettable polyfuse (F1) and a 6 V TVS (D6) on USB VBUS, and a bidirectional 5 V TVS (D7) on the output.

> **Rev B** (branch `rev-b`) is the current design. Every change is listed in [`Hardware/RevB/CHANGELOG.md`](Hardware/RevB/CHANGELOG.md).

## Table of Contents
- [Schematic](#schematic)
- [Layout](#layout)
- [3D Model](#3d-model)
- [Overview](#overview)
- [Specifications](#specifications)
- [Results](#results)
- [Software](#software)
- [Tech Stack](#tech-stack)
- [Equipment](#equipment)
- [Manufacturing](#manufacturing)
- [Repository Structure](#repository-structure)
- [Contact](#contact)
- [License](#license)

## Schematic
[![Signal Generator Schematic](Docs/Images/STM32-Based_Programmable_Waveform_Generator_Schematic.png)](Docs/Images/STM32-Based_Programmable_Waveform_Generator_Schematic.pdf)

## Layout
![Signal Generator PCB Layout](Docs/Images/STM32-Based_Programmable_Waveform_Generator_Schematic_Layout.png)

## 3D Model
![Signal Generator PCB 3D Model](Docs/Images/STM32-Based_Programmable_Waveform_Generator_3D_Model.png)

## Overview

The board is a compact USB-powered waveform generator centred on an STM32C031K6T6 microcontroller.

| Section                         | Description                                                                                                            |
| ---                             | ---                                                                                                                    |
| **Digital Core**                | The STM32 generates waveform data and drives an MCP4901 8-bit SPI DAC.                                                 |
| **Analog Front-End**            | An RC reconstruction filter (63 kHz), a TLV2372 dual op-amp and two MOSFET mute switches (sine/triangle path vs square path) produce the output, AC-coupled through 10 µF. |
| **User Interface**              | Three tactile switches: SW1 waveform, SW3 pot function (frequency/amplitude), SW2 reset. Five LEDs (SIN, TRI, SQR, AMP, FREQ). A front-panel Bourns PTV09A potentiometer sets frequency or amplitude: **clockwise = increase**. |
| **Power**                       | USB-C (5 V, 5.1 kΩ CC pull-downs) → polyfuse F1 and VBUS TVS D6 → ST LDL1117S33R 3.3 V LDO.                               |

## Specifications

| Parameter                         | Value                                  |
| --------------------------------- | -------------------------------------- |
| **Microcontroller**               | STM32C031K6T6, 48 MHz (internal HSI48) |
| **DAC**                           | MCP4901, 8-bit SPI, up to 200 kS/s     |
| **Waveforms**                     | Sine, triangle, and square             |
| **Frequency Range**               | 1 Hz–20 kHz, all waveforms             |
| **Frequency Accuracy**            | About ±1% (internal oscillator, no crystal) |
| **Amplitude**                     | 0–3.0 Vpp into ≥ 10 kΩ, set by potentiometer |
| **Square-Wave Edges**             | About 6 µs (DAC slew limited); best below about 10 kHz |
| **Output**                        | AC-coupled (10 µF), 49.9 Ω series; load ≥ 10 kΩ. Not designed to drive 50 Ω. |
| **Output DC Settling**            | About 10 s after power-up (R9·C2); at power-off the output dips about −1.5 V and recovers |
| **Power Input**                   | 5 V USB-C                              |
| **Current**                       | Rev B: to be measured                  |
| **Regulator**                     | ST LDL1117S33R, 3.3 V                  |
| **Board size**                    | 62 mm × 48 mm, 4 × M3 non-plated mounting holes |

## Results

**Rev B: to be measured.** The bring-up and test plan is Appendix G of [`REV_B_FIX_PLAN.md`](REV_B_FIX_PLAN.md).

The Rev A results table has been withdrawn. The Rev A firmware could not run on the STM32C031 as shipped (its clock setup was written for an STM32G0), so those figures cannot stand.

## Software

The firmware targets the STM32C031K6T6 and is written in C. It lives in [`Software/firmware`](Software/firmware/) as a CMake project with ST's STM32CubeC0 HAL and CMSIS sources included, so no CubeMX or STM32CubeIDE project is needed. The Rev A [`Software/main.c`](Software/main.c) is kept for reference only.

### Programming

1. Install the Arm GNU Toolchain (`arm-none-eabi-gcc`), CMake ≥ 3.20 and Ninja (macOS: `brew install --cask gcc-arm-embedded && brew install cmake ninja`).
2. Build:
   ```sh
   cd Software/firmware
   cmake -S . -B build -G Ninja
   cmake --build build
   ```
   This produces `build/waveform_generator.elf`, `.hex` and `.bin` (about 21 KB of the 32 KB flash).
3. Connect an ST-Link/V2 to the SWD header J1. The first time, read the option bytes and check that **NRST_MODE** is reset input/output; don't change them.
4. Flash: `STM32_Programmer_CLI -c port=SWD mode=UR -w build/waveform_generator.hex -v -rst`

Details, including the controls and the power-on state, are in [`Software/firmware/README.md`](Software/firmware/README.md).

## Tech Stack

| PCB Design | Firmware Development | Version Control | Repository Hosting | Circuit Simulation | IDE         | Language |
| :--------: | :------------------: | :-------------: | :----------------: | :----------------: | :---------: | :------: |
| ![KiCad](https://img.shields.io/badge/KiCad-10.0.5-314CB0?logo=kicad&logoColor=white) | ![STM32CubeC0](https://img.shields.io/badge/STM32CubeC0%20HAL-03234B?logo=stmicroelectronics&logoColor=white) ![CMake](https://img.shields.io/badge/CMake-064F8C?logo=cmake&logoColor=white) | ![Git](https://img.shields.io/badge/Git-F05032?logo=git&logoColor=white) | ![GitHub](https://img.shields.io/badge/GitHub-181717?logo=github&logoColor=white) | ![LTspice](https://img.shields.io/badge/LTspice-900028) | ![Neovim](https://img.shields.io/badge/Neovim-57A143?logo=neovim&logoColor=white) | ![C](https://img.shields.io/badge/C-A8B9CC?logo=c&logoColor=white) |

## Equipment

| Tool                   | Model                                          | Purpose |
| ---------------------- | ---------------------------------------------- | ------- |
| **Oscilloscope**       | Agilent Technologies InfiniiVision MSO-X 3034A | Waveform capture, THD, and rise/fall-time measurements |
| **Mixed-signal tool**  | Digilent Analog Discovery 3                    | Frequency-response and spectrum analysis               |
| **Multimeter**         | Tektronix DMM4020A                             | DC accuracy and current-draw measurements              |
| **Programmer**         | ST-Link/V2                                     | Firmware flashing and SWD debugging                    |
| **USB Power Analyzer** | —                                              | Input-current and efficiency verification              |
| **Soldering station**  | —                                              | Hand assembly of all SMD and through-hole components   |

## Manufacturing

Rev B production files are in the [`Manufacturing`](Manufacturing/) directory:

| File | Purpose |
| ---- | ------- |
| [`JLCPCB/Waveform_Generator_RevB_Gerbers.zip`](Manufacturing/JLCPCB/Waveform_Generator_RevB_Gerbers.zip) | Gerber and drill archive (PTH + NPTH), ready to upload to JLCPCB |
| [`JLCPCB/Waveform_Generator_RevB_JLCPCB_BOM.csv`](Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_BOM.csv) | Bill of materials with LCSC part numbers (JLCPCB format) |
| [`JLCPCB/Waveform_Generator_RevB_JLCPCB_CPL.csv`](Manufacturing/JLCPCB/Waveform_Generator_RevB_JLCPCB_CPL.csv) | Component placement list (JLCPCB format) |
| [`Gerbers`](Manufacturing/Gerbers/) | Individual Rev B Gerber and Excellon drill files |
| [`Assembly/STM32-Based_Programmable_Waveform_Generator-RevB-all-pos.csv`](Manufacturing/Assembly/STM32-Based_Programmable_Waveform_Generator-RevB-all-pos.csv) | KiCad component position file (generic pick-and-place) |

The Rev A JLCPCB files are archived in [`JLCPCB/RevA_archive/`](Manufacturing/JLCPCB/RevA_archive/) (with `Assembly/…-all-pos.csv` for Rev A positions) for reference only. **Do not order from them.** `Manufacturing/JLCPCB/` holds only the Rev B upload files and [`UPLOAD_CHECKLIST.md`](Manufacturing/JLCPCB/UPLOAD_CHECKLIST.md).

### Ordering from JLCPCB

1. Upload `Waveform_Generator_RevB_Gerbers.zip` (2-layer, 62 mm × 48 mm).
2. Enable PCB Assembly (top side), then upload `Waveform_Generator_RevB_JLCPCB_BOM.csv` and `Waveform_Generator_RevB_JLCPCB_CPL.csv`.
3. In the placement preview, check rotation and polarity for every part below before paying:

| Part | Check |
| ---- | ----- |
| U1 STM32C031 (LQFP-32) | Pin-1 dot matches the silk pin-1 mark |
| U2 MCP4901, U5 TLV2372 (SOIC-8) | Pin-1 chamfer/dot matches the silk |
| U4 LDL1117S33R (SOT-223) | Tab over the large pad |
| Q3, Q4 (SOT-23) | Single pin (drain) on the side with one pad |
| D1–D5 LEDs | Cathode mark matches the silk |
| D6 SMF6.0A (unidirectional TVS) | Cathode band toward the VBUS side |
| D7 SMF5.0CA | Bidirectional: either way round is electrically fine |
| C8 tantalum | Band (+) toward the + mark (+5V) |
| J2 USB-C | Opening faces the board edge; shell legs in their slots |
| RV1 PTV09A | Pins and tabs in their holes; shaft points straight up from the board |
| F1 polyfuse | Not polarized; check it sits on its pads |

> **Pre-order:** U1 (STM32C031K6T6, LCSC C5456169) was not in JLCPCB's assembly stock in the 2026-10-27 catalog snapshot. Pre-order it into your JLCPCB parts library before ordering, and recheck live stock for all Extended parts (RV1 had low stock).
>
> **Through-hole parts:** J1 (SWD header), J3 (output), SW1–SW3 and RV1 are through-hole. Choose JLCPCB's THT assembly option or hand-solder them. J2 (USB-C) is SMT with through-hole shell legs. TP1–TP4 are bare test pads and are not assembled. H1–H4 are non-plated holes.

Verify all fabrication outputs against the KiCad design before ordering.

## Repository Structure

```text
STM32-Based_Programmable_Waveform_Generator
├── .gitignore                                                                  Git ignore rules for KiCad and OS temporary files
├── Docs
│   └── Images                                                                  Rev B board render, layout, and schematic images
│       ├── STM32-Based_Programmable_Waveform_Generator_3D_Model.png            3D render of the board
│       ├── STM32-Based_Programmable_Waveform_Generator_Schematic_Layout.png    PCB layout
│       ├── STM32-Based_Programmable_Waveform_Generator_Schematic.png           Schematic (PNG)
│       └── STM32-Based_Programmable_Waveform_Generator_Schematic.pdf           Schematic (PDF)
├── Hardware
│   ├── KiCad_Files                                                             KiCad project, schematic, PCB, and project libraries
│   │   ├── 3D_Models                                                           STEP models (LM1117, TC33X and Micro-B are Rev A leftovers)
│   │   ├── Footprints/LM1117.pretty                                            Project regulator footprints
│   │   ├── Symbols/LM1117/LM1117.kicad_sym                                     Project regulator symbol (used for U4 LDL1117S33R, same pinout)
│   │   ├── STM32-Based_Programmable_Waveform_Generator.kicad_pcb               KiCad PCB file
│   │   ├── STM32-Based_Programmable_Waveform_Generator.kicad_pro               KiCad project file
│   │   ├── STM32-Based_Programmable_Waveform_Generator.kicad_sch               KiCad schematic file
│   │   └── sym-lib-table                                                       Project symbol library table
│   └── RevB                                                                    Rev B change record
│       ├── CHANGELOG.md                                                        Every Rev B fix: what, files, verification
│       ├── baseline/                                                           Rev A ERC/DRC/netlist/BOM baseline
│       ├── phase2/ … phase5/, release/                                         Verification evidence per phase
│       └── tools/                                                              Check and edit scripts used for Rev B
├── Manufacturing
│   ├── Assembly                                                                Generic position files (RevB and Rev A)
│   ├── Gerbers                                                                 Rev B Gerber (.gbr) and Excellon drill (PTH, NPTH) files
│   └── JLCPCB                                                                  Rev B upload files + UPLOAD_CHECKLIST.md; Rev A in RevA_archive/
├── Software
│   ├── LICENSE                                                                 MIT License for firmware
│   ├── main.c                                                                  Rev A firmware (reference only)
│   └── firmware                                                                Rev B firmware (CMake)
│       ├── CMakeLists.txt, cmake/                                              Build and toolchain files
│       ├── Core/                                                               Application sources (main.c, ISR, MSP, HAL config)
│       ├── Drivers/                                                            STM32CubeC0 HAL + CMSIS (ST BSD-3-Clause, Arm Apache-2.0)
│       ├── STM32C031K6TX_FLASH.ld                                              Linker script
│       └── tools/check_isr.sh                                                  Static check: no calls in the sample ISR
├── REV_B_FIX_PLAN.md                                                           Rev B fix plan, bring-up test plan (Appendix G)
├── LICENSE                                                                     CERN Open Hardware Licence Version 2 – Permissive for hardware
└── README.md                                                                   Project README
```

## Contact
- GitHub: [@devjamescollier](https://github.com/devjamescollier)
- Email: [jwcollie@usc.edu](mailto:jwcollie@usc.edu)

## License

Copyright © 2026 James Collier

The hardware design files are licensed under the CERN Open Hardware
Licence Version 2 – Permissive. See [LICENSE](LICENSE).

The firmware is licensed under the MIT License. See
[Software/LICENSE](Software/LICENSE). The vendored STM32CubeC0 HAL/CMSIS sources in
`Software/firmware/Drivers` keep their own licences (BSD-3-Clause, Apache-2.0).