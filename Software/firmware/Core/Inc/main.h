/**
  ******************************************************************************
  * @file    main.h
  * @brief   STM32C031K6T6 programmable waveform generator, Rev B firmware.
  ******************************************************************************
  */
#ifndef MAIN_H
#define MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

#include "stm32c0xx_hal.h"
#include <stdint.h>

/* ---- Pin map (matches the Rev B PCB; see REV_B_FIX_PLAN.md FW-00) ---------------------------- */
#define DAC_CS_PORT        GPIOB          /* PB0  MCP4901 /CS, idle high                           */
#define DAC_CS_PIN         GPIO_PIN_0
#define MUTE_SQUARE_PORT   GPIOB          /* PB5  Q3 gate: high = square path muted                */
#define MUTE_SQUARE_PIN    GPIO_PIN_5
#define MUTE_SINTRI_PORT   GPIOB          /* PB9  Q4 gate: high = sine/triangle path muted         */
#define MUTE_SINTRI_PIN    GPIO_PIN_9
#define LED_SINE_PIN       GPIO_PIN_6     /* PB6  D1 "SIN"                                         */
#define LED_TRIANGLE_PIN   GPIO_PIN_4     /* PB4  D2 "TRI"                                         */
#define LED_SQUARE_PIN     GPIO_PIN_7     /* PB7  D3 "SQR"                                         */
#define LED_AMPLITUDE_PIN  GPIO_PIN_1     /* PB1  D4 "AMP"                                         */
#define LED_FREQUENCY_PIN  GPIO_PIN_2     /* PB2  D5 "FREQ"                                        */
#define LED_PORT           GPIOB
#define BTN_WAVE_PORT      GPIOA          /* PA9  SW1 "WAVE" (active low)                          */
#define BTN_WAVE_PIN       GPIO_PIN_9
#define BTN_MODE_PORT      GPIOA          /* PA8  SW3 "MODE" (active low)                          */
#define BTN_MODE_PIN       GPIO_PIN_8
/* PA0 = ADC1_IN0 (RV1 wiper), PA7 = SPI1_MOSI (AF0), PB3 = SPI1_SCK (AF0).
 * PA13/PA14 = SWD (PA14 doubles as BOOT0), PF2 = NRST: never reconfigured by this firmware.      */

/* ---- Shared with the TIM16 sample ISR (stm32c0xx_it.c) ----------------------------------------- */
extern const uint8_t *volatile active_wave_table;
extern volatile uint32_t phase_accumulator;
extern volatile uint32_t phase_increment;

void Error_Handler(void);

#ifdef __cplusplus
}
#endif

#endif /* MAIN_H */
