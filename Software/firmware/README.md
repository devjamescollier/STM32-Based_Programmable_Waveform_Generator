# Rev B firmware (STM32C031K6T6)

CMake project with vendored STM32CubeC0 HAL/CMSIS (see `Drivers/VERSIONS.md`).

## Build

Requires `arm-none-eabi-gcc` (e.g. `brew install --cask gcc-arm-embedded`), CMake ≥ 3.20 and Ninja.

```sh
cmake -S . -B build -G Ninja
cmake --build build
./tools/check_isr.sh          # FW-04: no HAL / no calls in TIM16_IRQHandler
```

Outputs: `build/waveform_generator.{elf,hex,bin,map}`; flash/RAM use is printed by the linker.
Application sources build with `-Wall -Wextra -Werror`; vendored ST sources with `-Wall -Wextra`.

## Flash (SWD, J3)

STM32CubeProgrammer: `STM32_Programmer_CLI -c port=SWD mode=UR -w build/waveform_generator.hex -v -rst`
Check the option bytes first (VER-07 in `REV_B_FIX_PLAN.md`).

## Behaviour

| Item | Value |
|---|---|
| Clock | HSI48 ÷ 1 = 48 MHz, 1 flash wait state (set before raising SYSCLK) |
| DAC | MCP4901 via SPI1 @ 12 MHz, 16-bit frames, one frame per TIM16 update |
| Frequency | 1 Hz – 20 kHz, all waveforms; log pot law |
| Sine/triangle | 256-entry DDS table, ≤ 200 kS/s |
| Square | power-of-two samples/cycle with exact phase increment (no edge jitter); edges ≈ 6 µs (DAC slew) |
| Amplitude | DAC codes 4…252 (`DAC_MAX_AMPLITUDE` 124) |
| SW1 (PA9) | next waveform: sine → triangle → square |
| SW3 (PA8) | pot controls frequency ↔ amplitude; mode LED blinks at 4 Hz until the pot reaches the current value (pickup) |
| RV1 (PA0) | **clockwise = increase**. RV1 pin 3 (GND) is the PTV09's CW end, so the raw ADC falls clockwise; `ADC_ReadFiltered()` returns `4095 − average` (HW-12) |
| Power-on | square, 1 kHz, full amplitude; PB9 high / PB5 low from GPIO init |
