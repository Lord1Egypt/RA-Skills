/**
 * ds3231_port.h - DS3231 平台适配层（需在你自己的工程里实现这两个函数）
 *
 * 示例（STM32 HAL，I2C 句柄 hi2c1）：
 *   int ds3231_i2c_write(uint8_t dev, const uint8_t *buf, uint16_t len) {
 *       return HAL_I2C_Master_Transmit(&hi2c1, dev, (uint8_t *)buf, len, 100) == HAL_OK ? 0 : -1;
 *   }
 *   int ds3231_i2c_read(uint8_t dev, uint8_t *buf, uint16_t len) {
 *       return HAL_I2C_Master_Receive(&hi2c1, dev, buf, len, 100) == HAL_OK ? 0 : -1;
 *   }
 *
 * 注意：DS3231 的时间寄存器支持"从 0x00 起连续读 7 字节"（burst read），
 *      不要逐字节读——逐字节读会在秒进位瞬间读到跨秒的混合值。
 */
#ifndef DS3231_PORT_H
#define DS3231_PORT_H

#include <stdint.h>

/* 返回 0 成功，非 0 失败 */
int ds3231_i2c_write(uint8_t dev, const uint8_t *buf, uint16_t len);
int ds3231_i2c_read(uint8_t dev, uint8_t *buf, uint16_t len);

#endif /* DS3231_PORT_H */
