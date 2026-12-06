#!/bin/sh
# FW-04 verify: TIM16_IRQHandler must not call HAL (or any function).
# 1) source check: no "HAL_" identifier in the handler body.
# 2) object check (if the ELF exists): no bl/blx in its disassembly.
set -e
cd "$(dirname "$0")/.."
body=$(awk '/^void TIM16_IRQHandler\(void\)/{f=1} f{print} f&&/^}/{exit}' Core/Src/stm32c0xx_it.c)
[ -n "$body" ] || { echo "FAIL: TIM16_IRQHandler not found"; exit 1; }
if echo "$body" | grep -n 'HAL_' ; then echo "FAIL: HAL call in TIM16_IRQHandler (source)"; exit 1; fi
echo "PASS: no HAL_ identifier in TIM16_IRQHandler source ($(echo "$body" | wc -l | tr -d ' ') lines)"
ELF=${1:-build/waveform_generator.elf}
if [ -f "$ELF" ]; then
  dis=$(arm-none-eabi-objdump -d --disassemble=TIM16_IRQHandler "$ELF")
  if echo "$dis" | grep -E '\sblx?\s'; then echo "FAIL: call instruction in TIM16_IRQHandler (object)"; exit 1; fi
  echo "PASS: no bl/blx in TIM16_IRQHandler ($(echo "$dis" | grep -c '^ *[0-9a-f]*:') instructions)"
else
  echo "SKIP: $ELF not built; object check not run"
fi
