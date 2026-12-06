/**
  ******************************************************************************
  * @file    main.c
  * @brief   STM32C031K6T6 programmable waveform generator, Rev B firmware.
  *
  * DDS: TIM16 update interrupt -> 8-bit table sample -> MCP4901 over SPI1 (16-bit frame).
  * UI : SW1 (PA9) cycles waveform, SW3 (PA8) toggles pot function (frequency / amplitude),
  *      RV1 (PA0) sets the selected parameter with "pickup" after a mode change.
  * Fix IDs from REV_B_FIX_PLAN.md are referenced as FW-xx.
  ******************************************************************************
  */
#include "main.h"
#include <math.h>
#include <stdbool.h>
#include <stdint.h>

/* ---- Parameters ------------------------------------------------------------------------------ */
#define WAVE_TABLE_SIZE          256U
#define ADC_FULL_SCALE           4095U
#define DAC_MID_SCALE            128U
#define DAC_MAX_AMPLITUDE        124U       /* FW-08: DAC codes 4..252 (G1-A). 116 under G1-B.    */
#define MAX_ANALOG_FREQUENCY_HZ  20000UL    /* FW-09: 10 samples/cycle at 200 kS/s                 */
#define MAX_SQUARE_FREQUENCY_HZ  20000UL    /* FW-09: DAC slew limits edges to ~6 us               */
#define MIN_FREQUENCY_HZ         1UL
#define MAX_SAMPLE_RATE_HZ       200000UL
#define ADC_UPDATE_PERIOD_MS     10UL
#define ADC_CHANGE_THRESHOLD     8U         /* counts of hysteresis before acting on the pot       */
#define POT_PICKUP_WINDOW        64         /* FW-07: +/- counts around the current value          */
#define PICKUP_BLINK_MS          125UL      /* FW-07: 4 Hz blink of the new mode's LED              */
#define BTN_PRESS_MS             5U         /* FW-06                                                */
#define BTN_RELEASE_MS           30U        /* FW-06                                                */

typedef enum { WAVE_SINE = 0, WAVE_TRIANGLE, WAVE_SQUARE, WAVE_COUNT } Waveform_t;
typedef enum { CONTROL_FREQUENCY = 0, CONTROL_AMPLITUDE } ControlMode_t;

/* FW-06: button state machine */
typedef enum { BTN_UP, BTN_DOWN_PENDING, BTN_DOWN, BTN_UP_PENDING } BtnState;
typedef struct
{
  GPIO_TypeDef *port;
  uint16_t pin;
  BtnState st;
  uint32_t t;
} Button;

/* ---- Handles and state ----------------------------------------------------------------------- */
ADC_HandleTypeDef hadc1;
SPI_HandleTypeDef hspi1;
TIM_HandleTypeDef htim16;

static uint8_t wave_tables[2][WAVE_TABLE_SIZE];
const uint8_t *volatile active_wave_table = wave_tables[0];
volatile uint32_t phase_accumulator = 0U;
volatile uint32_t phase_increment = 0U;

static Waveform_t waveform = WAVE_SQUARE;            /* power-on default = square (HW-04 reset state) */
static ControlMode_t control_mode = CONTROL_FREQUENCY;
static uint8_t amplitude_code = DAC_MAX_AMPLITUDE;
static uint32_t frequency_hz = 1000U;

static Button btn_wave = {BTN_WAVE_PORT, BTN_WAVE_PIN, BTN_UP, 0U};
static Button btn_mode = {BTN_MODE_PORT, BTN_MODE_PIN, BTN_UP, 0U};

static bool pot_picked_up = true;                     /* apply the pot immediately after power-up */
static int32_t pickup_target = 0;
static int32_t pickup_side = 0;                       /* sign of (adc - target) on first read      */

/* ---- Prototypes ------------------------------------------------------------------------------ */
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_SPI1_Init(void);
static void MX_TIM16_Init(void);
static void MX_ADC1_Init(void);
static uint32_t TimerClock_Hz(void);
static void DAC_WriteBlocking(uint8_t sample);
static void WaveTable_Rebuild(void);
static void OutputRouting_Update(void);
static void WaveformLeds_Update(void);
static void ControlLeds_Update(bool blink_phase);
static uint16_t ADC_ReadFiltered(void);
static uint32_t MaxFrequency_Hz(void);
static uint32_t FrequencyFromAdc(uint16_t adc_value, uint32_t maximum_hz);
static int32_t AdcForCurrentValue(void);
static void GeneratorFrequency_Update(void);
static bool Button_Pressed(Button *b, uint32_t now);
static void UserInterface_Process(void);
static void SampleTimer_Start(void);

/* ======================================================================================== */
int main(void)
{
  HAL_Init();
  SystemClock_Config();               /* FW-01 */

  MX_GPIO_Init();                     /* FW-11: safe levels before any output is enabled */
  MX_SPI1_Init();                     /* FW-03 */
  MX_TIM16_Init();                    /* FW-02/FW-04 */
  MX_ADC1_Init();

  /* FW-11 start-up order: DAC mid-scale, routing, LEDs, then the sample clock. */
  DAC_WriteBlocking((uint8_t)DAC_MID_SCALE);
  WaveTable_Rebuild();
  OutputRouting_Update();
  WaveformLeds_Update();
  ControlLeds_Update(false);
  GeneratorFrequency_Update();
  SampleTimer_Start();

  while (1)
  {
    UserInterface_Process();          /* runs far faster than the 1 ms FW-06 requirement */
  }
}

/* ---- FW-01: 48 MHz from HSI48, 1 wait state ------------------------------------------------- */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef osc = {0};
  RCC_ClkInitTypeDef clk = {0};

  /* STM32CubeC0 v1.3.1 release-note limitation: set 1 flash wait state BEFORE raising
   * HSISYS to 48 MHz, otherwise flash runs at 48 MHz with 0 WS between the two HAL calls. */
  __HAL_FLASH_SET_LATENCY(FLASH_LATENCY_1);
  while (__HAL_FLASH_GET_LATENCY() != FLASH_LATENCY_1)
  {
  }

  osc.OscillatorType      = RCC_OSCILLATORTYPE_HSI;
  osc.HSIState            = RCC_HSI_ON;
  osc.HSIDiv              = RCC_HSI_DIV1;              /* HSI48 / 1 = 48 MHz */
  osc.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  if (HAL_RCC_OscConfig(&osc) != HAL_OK)
  {
    Error_Handler();
  }

  clk.ClockType      = RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_PCLK1;
  clk.SYSCLKSource   = RCC_SYSCLKSOURCE_HSI;
  clk.SYSCLKDivider  = RCC_SYSCLK_DIV1;
  clk.AHBCLKDivider  = RCC_HCLK_DIV1;
  clk.APB1CLKDivider = RCC_APB1_DIV1;
  if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_1) != HAL_OK)
  {
    Error_Handler();
  }
}

/* ---- FW-02: timer kernel clock computed at run time ----------------------------------------- */
static uint32_t TimerClock_Hz(void)
{
  uint32_t pclk = HAL_RCC_GetPCLK1Freq();
  if ((RCC->CFGR & RCC_CFGR_PPRE) != 0U)      /* APB prescaler != 1 -> timers run at 2 x PCLK */
  {
    pclk *= 2U;
  }
  return pclk;
}

/* ---- DAC (used only before the sample ISR starts) -------------------------------------------- */
static void DAC_WriteBlocking(uint8_t sample)
{
  const uint16_t frame = (uint16_t)(0x3000U | ((uint32_t)sample << 4));  /* ch A, unbuffered, 1x, active */
  DAC_CS_PORT->BRR = DAC_CS_PIN;
  *(__IO uint16_t *)&SPI1->DR = frame;
  while ((SPI1->SR & SPI_SR_TXE) == 0U)
  {
  }
  while ((SPI1->SR & SPI_SR_BSY) != 0U)
  {
  }
  DAC_CS_PORT->BSRR = DAC_CS_PIN;
  while ((SPI1->SR & SPI_SR_RXNE) != 0U)
  {
    (void)*(__IO uint16_t *)&SPI1->DR;
  }
}

/* ---- Wave tables (double-buffered, swapped atomically) -------------------------------------- */
static void WaveTable_Rebuild(void)
{
  uint8_t *const build =
      (active_wave_table == wave_tables[0]) ? wave_tables[1] : wave_tables[0];

  for (uint32_t i = 0U; i < WAVE_TABLE_SIZE; ++i)
  {
    int32_t s;
    switch (waveform)
    {
      case WAVE_SINE:
        s = (int32_t)lroundf(sinf((2.0f * 3.14159265358979f * (float)i) / (float)WAVE_TABLE_SIZE) *
                             (float)amplitude_code);
        break;
      case WAVE_TRIANGLE:
        if (i < 64U)
        {
          s = (int32_t)((i * (uint32_t)amplitude_code) / 64U);
        }
        else if (i < 192U)
        {
          s = (int32_t)amplitude_code - (int32_t)(((i - 64U) * 2U * (uint32_t)amplitude_code) / 128U);
        }
        else
        {
          s = -(int32_t)amplitude_code + (int32_t)(((i - 192U) * (uint32_t)amplitude_code) / 64U);
        }
        break;
      case WAVE_SQUARE:
      default:
        s = (i < (WAVE_TABLE_SIZE / 2U)) ? (int32_t)amplitude_code : -(int32_t)amplitude_code;
        break;
    }
    build[i] = (uint8_t)((int32_t)DAC_MID_SCALE + s);   /* 4..252 with DAC_MAX_AMPLITUDE = 124 */
  }

  __disable_irq();
  active_wave_table = build;
  __enable_irq();
}

/* ---- FW-11: "make before break" path switching ----------------------------------------------- */
static void OutputRouting_Update(void)
{
  if (waveform == WAVE_SQUARE)
  {
    HAL_GPIO_WritePin(MUTE_SINTRI_PORT, MUTE_SINTRI_PIN, GPIO_PIN_SET);    /* mute sine/tri first */
    HAL_GPIO_WritePin(MUTE_SQUARE_PORT, MUTE_SQUARE_PIN, GPIO_PIN_RESET);  /* then release square */
  }
  else
  {
    HAL_GPIO_WritePin(MUTE_SQUARE_PORT, MUTE_SQUARE_PIN, GPIO_PIN_SET);    /* mute square first   */
    HAL_GPIO_WritePin(MUTE_SINTRI_PORT, MUTE_SINTRI_PIN, GPIO_PIN_RESET);  /* then release sine/tri */
  }
}

static void WaveformLeds_Update(void)
{
  HAL_GPIO_WritePin(LED_PORT, LED_SINE_PIN, (waveform == WAVE_SINE) ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(LED_PORT, LED_TRIANGLE_PIN, (waveform == WAVE_TRIANGLE) ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(LED_PORT, LED_SQUARE_PIN, (waveform == WAVE_SQUARE) ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

/* blink_phase: while waiting for pot pickup, the active mode's LED blinks (FW-07). */
static void ControlLeds_Update(bool blink_phase)
{
  const bool amp_on  = (control_mode == CONTROL_AMPLITUDE) && (pot_picked_up || blink_phase);
  const bool freq_on = (control_mode == CONTROL_FREQUENCY) && (pot_picked_up || blink_phase);
  HAL_GPIO_WritePin(LED_PORT, LED_AMPLITUDE_PIN, amp_on ? GPIO_PIN_SET : GPIO_PIN_RESET);
  HAL_GPIO_WritePin(LED_PORT, LED_FREQUENCY_PIN, freq_on ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

/* ---- Pot / ADC --------------------------------------------------------------------------------- */
static uint16_t ADC_ReadFiltered(void)
{
  uint32_t sum = 0U;
  for (uint32_t i = 0U; i < 8U; ++i)
  {
    if (HAL_ADC_Start(&hadc1) != HAL_OK)
    {
      Error_Handler();
    }
    if (HAL_ADC_PollForConversion(&hadc1, 2U) != HAL_OK)
    {
      Error_Handler();
    }
    sum += HAL_ADC_GetValue(&hadc1);
  }
  /* HW-12: RV1 pin 1 = +3.3V, pin 3 = GND, and pin 3 is the PTV09's CW end (taper chart, p.4),
   * so the raw reading falls when turned clockwise. Invert here, the single point where the
   * averaged value is produced, so clockwise = increase for FW-07 pickup and both mappings. */
  return (uint16_t)(ADC_FULL_SCALE - ((sum + 4U) / 8U));
}

static uint32_t MaxFrequency_Hz(void)
{
  return (waveform == WAVE_SQUARE) ? MAX_SQUARE_FREQUENCY_HZ : MAX_ANALOG_FREQUENCY_HZ;
}

/* Logarithmic pot law: adc 0 -> 1 Hz, adc full scale -> maximum_hz. */
static uint32_t FrequencyFromAdc(uint16_t adc_value, uint32_t maximum_hz)
{
  const float position = (float)adc_value / (float)ADC_FULL_SCALE;
  uint32_t f = (uint32_t)lroundf(powf((float)maximum_hz, position));
  if (f < MIN_FREQUENCY_HZ)
  {
    f = MIN_FREQUENCY_HZ;
  }
  if (f > maximum_hz)
  {
    f = maximum_hz;
  }
  return f;
}

/* FW-07: pot position that corresponds to the value currently in effect. */
static int32_t AdcForCurrentValue(void)
{
  if (control_mode == CONTROL_FREQUENCY)
  {
    return (int32_t)lroundf((float)ADC_FULL_SCALE * logf((float)frequency_hz) / logf((float)MaxFrequency_Hz()));
  }
  return (int32_t)(((uint32_t)amplitude_code * ADC_FULL_SCALE + (DAC_MAX_AMPLITUDE / 2U)) / DAC_MAX_AMPLITUDE);
}

/* ---- FW-05: phase-continuous frequency change -------------------------------------------------- */
static void GeneratorFrequency_Update(void)
{
  const uint32_t clk = TimerClock_Hz();
  uint32_t sample_rate;
  uint32_t ticks;
  uint32_t increment;

  if (waveform == WAVE_SQUARE)
  {
    /* Square: n = power-of-two samples per cycle with an EXACT increment 2^32/n, so every
     * edge lands on a sample (no +/-1-sample edge jitter). Smallest n whose period fits the
     * 16-bit timer keeps the ISR load minimal; frequency error = tick rounding (< 0.05 %). */
    uint32_t n = 2U;
    while (((clk + (frequency_hz * n) / 2U) / (frequency_hz * n)) > 65536U)
    {
      n *= 2U;
    }
    ticks = (clk + (frequency_hz * n) / 2U) / (frequency_hz * n);
    increment = (uint32_t)(0x100000000ULL / n);
    TIM16->ARR = ticks - 1U;
    __disable_irq();
    phase_increment = increment;
    __enable_irq();
    return;
  }

  sample_rate = frequency_hz * WAVE_TABLE_SIZE;
  if (sample_rate > MAX_SAMPLE_RATE_HZ)
  {
    sample_rate = MAX_SAMPLE_RATE_HZ;
  }
  ticks = (clk + (sample_rate / 2U)) / sample_rate;
  if (ticks < 1U)
  {
    ticks = 1U;
  }
  if (ticks > 65536U)
  {
    ticks = 65536U;          /* lowest rate = clk / 65536 = 732 S/s at 48 MHz; DDS keeps f exact */
  }
  /* Increment from the ACTUAL sample rate clk/ticks: inc = f * 2^32 * ticks / clk */
  increment = (uint32_t)((((uint64_t)frequency_hz << 32) * ticks + (clk / 2U)) / clk);

  TIM16->ARR = ticks - 1U;   /* ARPE set: takes effect at the next update, no counter reset */
  __disable_irq();
  phase_increment = increment;   /* phase_accumulator is NOT reset (no phase step)          */
  __enable_irq();
}

/* ---- FW-06: button debounce state machine ------------------------------------------------------ */
static bool Button_Pressed(Button *b, uint32_t now)
{
  const bool low = (HAL_GPIO_ReadPin(b->port, b->pin) == GPIO_PIN_RESET);
  switch (b->st)
  {
    case BTN_UP:
      if (low)
      {
        b->st = BTN_DOWN_PENDING;
        b->t = now;
      }
      break;
    case BTN_DOWN_PENDING:
      if (!low)
      {
        b->st = BTN_UP;
      }
      else if ((now - b->t) >= BTN_PRESS_MS)
      {
        b->st = BTN_DOWN;
        return true;
      }
      break;
    case BTN_DOWN:
      if (!low)
      {
        b->st = BTN_UP_PENDING;
        b->t = now;
      }
      break;
    case BTN_UP_PENDING:
      if (low)
      {
        b->st = BTN_DOWN;
      }
      else if ((now - b->t) >= BTN_RELEASE_MS)
      {
        b->st = BTN_UP;
      }
      break;
    default:
      b->st = BTN_UP;
      break;
  }
  return false;
}

/* ---- Main-loop UI -------------------------------------------------------------------------------- */
static void UserInterface_Process(void)
{
  static uint32_t last_adc_ms = 0U;
  static uint16_t previous_adc = 0xFFFFU;
  const uint32_t now = HAL_GetTick();

  if (Button_Pressed(&btn_wave, now))
  {
    waveform = (Waveform_t)(((uint32_t)waveform + 1U) % (uint32_t)WAVE_COUNT);
    if (frequency_hz > MaxFrequency_Hz())
    {
      frequency_hz = MaxFrequency_Hz();
    }
    WaveTable_Rebuild();
    OutputRouting_Update();
    WaveformLeds_Update();
    GeneratorFrequency_Update();
  }

  if (Button_Pressed(&btn_mode, now))
  {
    control_mode = (control_mode == CONTROL_FREQUENCY) ? CONTROL_AMPLITUDE : CONTROL_FREQUENCY;
    /* FW-07: do not jump to the pot position; wait until it reaches the current value. */
    pot_picked_up = false;
    pickup_target = AdcForCurrentValue();
    pickup_side = 0;
  }

  if ((now - last_adc_ms) >= ADC_UPDATE_PERIOD_MS)
  {
    const uint16_t adc = ADC_ReadFiltered();
    last_adc_ms = now;

    if (!pot_picked_up)
    {
      const int32_t diff = (int32_t)adc - pickup_target;
      const int32_t side = (diff > 0) ? 1 : ((diff < 0) ? -1 : 0);
      if ((diff <= POT_PICKUP_WINDOW) && (diff >= -POT_PICKUP_WINDOW))
      {
        pot_picked_up = true;
      }
      else if (pickup_side == 0)
      {
        pickup_side = side;
      }
      else if (side != pickup_side)
      {
        pot_picked_up = true;      /* crossed the target between two reads */
      }
    }

    if (pot_picked_up &&
        ((previous_adc == 0xFFFFU) ||
         (((adc > previous_adc) ? (uint32_t)(adc - previous_adc) : (uint32_t)(previous_adc - adc)) >= ADC_CHANGE_THRESHOLD)))
    {
      previous_adc = adc;
      if (control_mode == CONTROL_AMPLITUDE)
      {
        const uint8_t a = (uint8_t)(((uint32_t)adc * DAC_MAX_AMPLITUDE + (ADC_FULL_SCALE / 2U)) / ADC_FULL_SCALE);
        if (a != amplitude_code)
        {
          amplitude_code = a;
          WaveTable_Rebuild();
        }
      }
      else
      {
        const uint32_t f = FrequencyFromAdc(adc, MaxFrequency_Hz());
        if (f != frequency_hz)
        {
          frequency_hz = f;
          GeneratorFrequency_Update();
        }
      }
    }
  }

  ControlLeds_Update(((now / PICKUP_BLINK_MS) & 1U) != 0U);
}

/* ---- FW-04: TIM16 drives the sample ISR directly (see stm32c0xx_it.c) --------------------------- */
static void SampleTimer_Start(void)
{
  TIM16->CR1 |= TIM_CR1_ARPE;          /* FW-04/05: buffered ARR                          */
  TIM16->EGR = TIM_EGR_UG;             /* load ARR/PSC now                                 */
  __HAL_TIM_CLEAR_FLAG(&htim16, TIM_FLAG_UPDATE);
  __HAL_TIM_ENABLE_IT(&htim16, TIM_IT_UPDATE);
  HAL_NVIC_SetPriority(TIM16_IRQn, 0U, 0U);   /* highest priority (SysTick is lowest) */
  HAL_NVIC_EnableIRQ(TIM16_IRQn);
  __HAL_TIM_ENABLE(&htim16);
}

/* ---- Peripheral init ------------------------------------------------------------------------------ */
static void MX_ADC1_Init(void)
{
  ADC_ChannelConfTypeDef ch = {0};

  hadc1.Instance = ADC1;
  hadc1.Init.ClockPrescaler = ADC_CLOCK_SYNC_PCLK_DIV2;
  hadc1.Init.Resolution = ADC_RESOLUTION_12B;
  hadc1.Init.DataAlign = ADC_DATAALIGN_RIGHT;
  hadc1.Init.ScanConvMode = ADC_SCAN_DISABLE;
  hadc1.Init.EOCSelection = ADC_EOC_SINGLE_CONV;
  hadc1.Init.LowPowerAutoWait = DISABLE;
  hadc1.Init.LowPowerAutoPowerOff = DISABLE;
  hadc1.Init.ContinuousConvMode = DISABLE;
  hadc1.Init.NbrOfConversion = 1;
  hadc1.Init.DiscontinuousConvMode = DISABLE;
  hadc1.Init.ExternalTrigConv = ADC_SOFTWARE_START;
  hadc1.Init.ExternalTrigConvEdge = ADC_EXTERNALTRIGCONVEDGE_NONE;
  hadc1.Init.DMAContinuousRequests = DISABLE;
  hadc1.Init.Overrun = ADC_OVR_DATA_PRESERVED;
  hadc1.Init.SamplingTimeCommon1 = ADC_SAMPLETIME_19CYCLES_5;
  hadc1.Init.SamplingTimeCommon2 = ADC_SAMPLETIME_19CYCLES_5;
  hadc1.Init.OversamplingMode = DISABLE;
  hadc1.Init.TriggerFrequencyMode = ADC_TRIGGER_FREQ_HIGH;
  if (HAL_ADC_Init(&hadc1) != HAL_OK)
  {
    Error_Handler();
  }
  ch.Channel = ADC_CHANNEL_0;
  ch.Rank = ADC_REGULAR_RANK_1;
  ch.SamplingTime = ADC_SAMPLINGTIME_COMMON_1;
  if (HAL_ADC_ConfigChannel(&hadc1, &ch) != HAL_OK)
  {
    Error_Handler();
  }
  if (HAL_ADCEx_Calibration_Start(&hadc1) != HAL_OK)
  {
    Error_Handler();
  }
}

/* FW-03: 48 MHz / 4 = 12 MHz (MCP4901 max 20 MHz), 16-bit frames, mode 0,0, enabled once. */
static void MX_SPI1_Init(void)
{
  hspi1.Instance = SPI1;
  hspi1.Init.Mode = SPI_MODE_MASTER;
  hspi1.Init.Direction = SPI_DIRECTION_2LINES;
  hspi1.Init.DataSize = SPI_DATASIZE_16BIT;
  hspi1.Init.CLKPolarity = SPI_POLARITY_LOW;
  hspi1.Init.CLKPhase = SPI_PHASE_1EDGE;
  hspi1.Init.NSS = SPI_NSS_SOFT;
  hspi1.Init.BaudRatePrescaler = SPI_BAUDRATEPRESCALER_4;
  hspi1.Init.FirstBit = SPI_FIRSTBIT_MSB;
  hspi1.Init.TIMode = SPI_TIMODE_DISABLE;
  hspi1.Init.CRCCalculation = SPI_CRCCALCULATION_DISABLE;
  hspi1.Init.CRCPolynomial = 7;
  hspi1.Init.CRCLength = SPI_CRC_LENGTH_DATASIZE;
  hspi1.Init.NSSPMode = SPI_NSS_PULSE_DISABLE;
  if (HAL_SPI_Init(&hspi1) != HAL_OK)
  {
    Error_Handler();
  }
  __HAL_SPI_ENABLE(&hspi1);
}

/* FW-02/FW-04: TIM16 at the full timer clock; period set by GeneratorFrequency_Update(). */
static void MX_TIM16_Init(void)
{
  htim16.Instance = TIM16;
  htim16.Init.Prescaler = 0;
  htim16.Init.CounterMode = TIM_COUNTERMODE_UP;
  htim16.Init.Period = 0xFFFFU;
  htim16.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
  htim16.Init.RepetitionCounter = 0;
  htim16.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_ENABLE;
  if (HAL_TIM_Base_Init(&htim16) != HAL_OK)
  {
    Error_Handler();
  }
}

/* FW-06/FW-10/FW-11: safe output levels first; buttons are plain inputs (no EXTI). */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef g = {0};

  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /* Output data register BEFORE switching the pins to outputs:
   * PB0 /CS high, PB9 high (sine/tri muted), PB5 low (square path active), LEDs off. */
  HAL_GPIO_WritePin(GPIOB, DAC_CS_PIN | MUTE_SINTRI_PIN, GPIO_PIN_SET);
  HAL_GPIO_WritePin(GPIOB, MUTE_SQUARE_PIN | LED_SINE_PIN | LED_TRIANGLE_PIN | LED_SQUARE_PIN |
                               LED_AMPLITUDE_PIN | LED_FREQUENCY_PIN,
                    GPIO_PIN_RESET);

  g.Pin = DAC_CS_PIN | MUTE_SINTRI_PIN | MUTE_SQUARE_PIN | LED_SINE_PIN | LED_TRIANGLE_PIN |
          LED_SQUARE_PIN | LED_AMPLITUDE_PIN | LED_FREQUENCY_PIN;
  g.Mode = GPIO_MODE_OUTPUT_PP;
  g.Pull = GPIO_NOPULL;
  g.Speed = GPIO_SPEED_FREQ_HIGH;          /* /CS edge timing for the 200 kS/s ISR */
  HAL_GPIO_Init(GPIOB, &g);

  g.Pin = BTN_WAVE_PIN | BTN_MODE_PIN;
  g.Mode = GPIO_MODE_INPUT;
  g.Pull = GPIO_PULLUP;
  g.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOA, &g);
}

void Error_Handler(void)
{
  __disable_irq();
  while (1)
  {
  }
}

#ifdef USE_FULL_ASSERT
void assert_failed(uint8_t *file, uint32_t line)
{
  (void)file;
  (void)line;
}
#endif
