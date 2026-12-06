#ifndef STM32C0XX_IT_H
#define STM32C0XX_IT_H

void NMI_Handler(void);
void HardFault_Handler(void);
void SVC_Handler(void);
void PendSV_Handler(void);
void SysTick_Handler(void);
void TIM16_IRQHandler(void);

#endif /* STM32C0XX_IT_H */
