cmake_minimum_required(VERSION 3.20)

if(NOT CMAKE_TOOLCHAIN_FILE)
  set(CMAKE_TOOLCHAIN_FILE ${CMAKE_CURRENT_SOURCE_DIR}/cmake/arm-none-eabi.cmake)
endif()
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE MinSizeRel)
endif()

project(waveform_generator C ASM)

set(MCU_FLAGS -mcpu=cortex-m0plus -mthumb)
set(DRV ${CMAKE_CURRENT_SOURCE_DIR}/Drivers)
set(HAL ${DRV}/STM32C0xx_HAL_Driver/Src)

set(HAL_SOURCES
  ${HAL}/stm32c0xx_hal.c
  ${HAL}/stm32c0xx_hal_adc.c
  ${HAL}/stm32c0xx_hal_adc_ex.c
  ${HAL}/stm32c0xx_hal_cortex.c
  ${HAL}/stm32c0xx_hal_dma.c
  ${HAL}/stm32c0xx_hal_dma_ex.c
  ${HAL}/stm32c0xx_hal_exti.c
  ${HAL}/stm32c0xx_hal_flash.c
  ${HAL}/stm32c0xx_hal_flash_ex.c
  ${HAL}/stm32c0xx_hal_gpio.c
  ${HAL}/stm32c0xx_hal_pwr.c
  ${HAL}/stm32c0xx_hal_pwr_ex.c
  ${HAL}/stm32c0xx_hal_rcc.c
  ${HAL}/stm32c0xx_hal_rcc_ex.c
  ${HAL}/stm32c0xx_hal_spi.c
  ${HAL}/stm32c0xx_hal_spi_ex.c
  ${HAL}/stm32c0xx_hal_tim.c
  ${HAL}/stm32c0xx_hal_tim_ex.c
)

set(APP_SOURCES
  Core/Src/main.c
  Core/Src/stm32c0xx_it.c
  Core/Src/stm32c0xx_hal_msp.c
  Core/Src/crt_glue.c
)

add_executable(waveform_generator
  ${APP_SOURCES}
  ${HAL_SOURCES}
  ${DRV}/CMSIS/Device/ST/STM32C0xx/Source/system_stm32c0xx.c
  ${DRV}/CMSIS/Device/ST/STM32C0xx/Source/startup_stm32c031xx.s
)

target_compile_definitions(waveform_generator PRIVATE STM32C031xx USE_HAL_DRIVER)
target_include_directories(waveform_generator PRIVATE
  Core/Inc
  ${DRV}/STM32C0xx_HAL_Driver/Inc
  ${DRV}/CMSIS/Device/ST/STM32C0xx/Include
  ${DRV}/CMSIS/Include
)
target_compile_options(waveform_generator PRIVATE
  ${MCU_FLAGS} -std=gnu11 -ffunction-sections -fdata-sections -g3
  $<$<COMPILE_LANGUAGE:C>:-Wall -Wextra>
  $<$<COMPILE_LANGUAGE:ASM>:-x assembler-with-cpp>
)
# Application code must be warning-free (FW verify); vendored ST code is not modified.
set_source_files_properties(${APP_SOURCES} PROPERTIES COMPILE_OPTIONS "-Werror")

target_link_options(waveform_generator PRIVATE
  ${MCU_FLAGS}
  -T${CMAKE_CURRENT_SOURCE_DIR}/STM32C031K6TX_FLASH.ld
  --specs=nano.specs --specs=nosys.specs -nostartfiles
  -Wl,--gc-sections -Wl,--print-memory-usage
  -Wl,-Map=${CMAKE_CURRENT_BINARY_DIR}/waveform_generator.map
)
target_link_libraries(waveform_generator PRIVATE m)

add_custom_command(TARGET waveform_generator POST_BUILD
  COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:waveform_generator> waveform_generator.hex
  COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:waveform_generator> waveform_generator.bin
  COMMAND ${CMAKE_SIZE} $<TARGET_FILE:waveform_generator>
)
