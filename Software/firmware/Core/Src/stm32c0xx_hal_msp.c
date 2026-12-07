/**
  ******************************************************************************
  * @file    stm32c0xx_hal_msp.c
  * @brief   MSP init: clocks and pins for ADC1 (PA0), SPI1 (PA7 MOSI, PB3 SCK, AF0) and TIM16.
  *          AF numbers from ST's STM32_open_pin_data (STM32C031K(4-6)Tx, GPIO STM32C0xx_453_gpio_v1_0).
  ******************************************************************************
  */
#include "main.h"

void HAL_MspInit(void)
{
  __HAL_RCC_SYSCFG_CLK_ENABLE();
  __HAL_RCC_PWR_CLK_ENABLE();
}

void HAL_ADC_MspInit(ADC_HandleTypeDef *hadc)
{
  GPIO_InitTypeDef g = {0};
  if (hadc->Instance == ADC1)
  {
    __HAL_RCC_ADC_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    g.Pin = GPIO_PIN_0;                 /* ADC1_IN0, RV1 wiper */
    g.Mode = GPIO_MODE_ANALOG;
    g.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &g);
  }
}

void HAL_SPI_MspInit(SPI_HandleTypeDef *hspi)
{
  GPIO_InitTypeDef g = {0};
  if (hspi->Instance == SPI1)
  {
    __HAL_RCC_SPI1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();

    g.Pin = GPIO_PIN_7;                 /* PA7 SPI1_MOSI */
    g.Mode = GPIO_MODE_AF_PP;
    g.Pull = GPIO_NOPULL;
    g.Speed = GPIO_SPEED_FREQ_VERY_HIGH;
    g.Alternate = GPIO_AF0_SPI1;
    HAL_GPIO_Init(GPIOA, &g);

    g.Pin = GPIO_PIN_3;                 /* PB3 SPI1_SCK */
    HAL_GPIO_Init(GPIOB, &g);
  }
}

void HAL_TIM_Base_MspInit(TIM_HandleTypeDef *htim)
{
  if (htim->Instance == TIM16)
  {
    __HAL_RCC_TIM16_CLK_ENABLE();       /* NVIC is configured in SampleTimer_Start() */
  }
}
