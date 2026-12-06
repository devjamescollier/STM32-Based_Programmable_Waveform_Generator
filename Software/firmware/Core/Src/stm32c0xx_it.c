/**
  ******************************************************************************
  * @file    stm32c0xx_it.c
  * @brief   Interrupt handlers. TIM16_IRQHandler is the DDS sample ISR (FW-04):
  *          register access only, no HAL calls (checked by tools/check_isr.sh).
  ******************************************************************************
  */
#include "main.h"
#include "stm32c0xx_it.h"

void NMI_Handler(void)
{
  while (1)
  {
  }
}

void HardFault_Handler(void)
{
  while (1)
  {
  }
}

void SVC_Handler(void)
{
}

void PendSV_Handler(void)
{
}

void SysTick_Handler(void)
{
  HAL_IncTick();
}

/* FW-04: one MCP4901 sample per TIM16 update. Target < 2.5 us at 48 MHz (measure on PB0, VER-08). */
void TIM16_IRQHandler(void)
{
  TIM16->SR = ~TIM_SR_UIF;                                       /* clear update flag            */
  const uint8_t idx = (uint8_t)(phase_accumulator >> 24);
  phase_accumulator += phase_increment;
  const uint16_t frame = (uint16_t)(0x3000u | ((uint32_t)active_wave_table[idx] << 4));
  GPIOB->BRR = GPIO_PIN_0;                                       /* /CS low                      */
  *(__IO uint16_t *)&SPI1->DR = frame;                           /* one 16-bit frame             */
  while ((SPI1->SR & SPI_SR_TXE) == 0u)
  {
  }
  while ((SPI1->SR & SPI_SR_BSY) != 0u)
  {
  }
  GPIOB->BSRR = GPIO_PIN_0;                                      /* /CS high: DAC latches (LDAC=GND) */
  while ((SPI1->SR & SPI_SR_RXNE) != 0u)                         /* drain RX                     */
  {
    (void)*(__IO uint16_t *)&SPI1->DR;
  }
}
