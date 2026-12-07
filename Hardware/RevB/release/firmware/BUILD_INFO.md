# Rev B firmware image for bring-up

| Item | Value |
|---|---|
| Built from commit | `842f2bb888ba3b68302b4ca289835a33ab38bcb6` (rev-b; last firmware-source change `d2883bd`) |
| Toolchain | arm-none-eabi-gcc (Arm GNU Toolchain 15.3.Rel2 (Build arm-15.181)) 15.3.1 20260627, CMake 4.5.1, Ninja 1.13.2 |
| Build | `cmake -S Software/firmware -B build -G Ninja && cmake --build build` (clean, MinSizeRel / -Os) |
| Warnings | 0 in application code (-Wall -Wextra -Werror); 3 in unmodified vendored ST HAL (unused parameters, see FW-00) |
| FLASH / RAM | 20 784 B / 32 KB (63.4 %), 2 488 B / 12 KB (20.3 %) |
| ISR check | `tools/check_isr.sh`: no HAL_ in source; 49 instructions, no bl/blx |

SHA-256 (also in `SHA256SUMS`):

```
65dcb9cc89cb11788cdf63b99847f28bffa5bd3779665db9f045f7d5bd0784d2  waveform_generator.elf
a7ea0bf3ab8475bf8643b53d712cb417e2b352b7e6cabc64c88f315f0572ac6a  waveform_generator.hex
```

Flash: `STM32_Programmer_CLI -c port=SWD mode=UR -w waveform_generator.hex -v -rst` (read the option bytes first, VER-07).
