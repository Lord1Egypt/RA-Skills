/**
 * stepper_28byj48_port.h - 28BYJ-48 平台适配层（示例：STM32 HAL 4 路 GPIO）
 *
 * 移植：只改这个文件。ULN2003 板 IN1-IN4 ↔ 4 路 GPIO 推挽输出。
 */
#ifndef STEPPER_28BYJ48_PORT_H
#define STEPPER_28BYJ48_PORT_H

#include <stdint.h>
#include "stm32f4xx_hal.h"

/* ===== 4 路 GPIO（改成你的引脚；IN1-IN4 与 bit0-3 对应） ===== */
static inline void stepper_write_phase(int pattern)
{
    /* 示例：PB0-PB3 → IN1-IN4，一次写 4 位。
     * BSRR 低 16 位置位、高 16 位复位：
     *   set   = pattern 里为 1 的位
     *   reset = pattern 里为 0 的位，左移 16 位到复位半区
     * 2026-12-22 fix：旧写法 (base<<4) 把 GPIO_PIN_0 左移 4 位 = GPIO_PIN_4，
     * 实际是置位 PB4 而不是清 PB0-PB3，相位切换时旧线圈保持导通。 */
    uint32_t base  = GPIO_PIN_0;
    uint32_t set   = ((uint32_t)(pattern & 0xF) * base);
    uint32_t reset = (((uint32_t)(~pattern) & 0xF) * base);
    GPIOB->BSRR = (reset << 16) | set;
}

/* ===== 延时（HAL_Delay 毫秒粒度即可，半步延时通常 1-10ms 量级） ===== */
static inline void stepper_delay_us(uint32_t us)
{
    uint32_t ms = us / 1000U + 1U;
    HAL_Delay(ms);
}

#endif /* STEPPER_28BYJ48_PORT_H */
