/**
 * at24c02_port.h - AT24C02 平台适配层（需在你自己的工程里实现这三个函数）
 *
 * 示例（STM32 HAL，I2C 句柄 hi2c1）：
 *   int at24c02_i2c_write(uint8_t dev, const uint8_t *buf, uint16_t len) {
 *       return HAL_I2C_Master_Transmit(&hi2c1, dev, (uint8_t *)buf, len, 100) == HAL_OK ? 0 : -1;
 *   }
 *   int at24c02_i2c_read(uint8_t dev, uint8_t *buf, uint16_t len) {
 *       return HAL_I2C_Master_Receive(&hi2c1, dev, buf, len, 100) == HAL_OK ? 0 : -1;
 *   }
 *   void at24c02_delay_ms(uint32_t ms) { HAL_Delay(ms); }
 *
 * 注意：读操作前必须先发"写地址 + 字地址"设指针，再由驱动层发起读；
 *      不同 HAL 的 Mem_Read 已经把这两步封装好，可自行替换实现。
 *      **页写后必须等 twr（5ms），这是丢写的第一大原因。**
 */
#ifndef AT24C02_PORT_H
#define AT24C02_PORT_H

#include <stdint.h>

/* 返回 0 成功，非 0 失败 */
int  at24c02_i2c_write(uint8_t dev, const uint8_t *buf, uint16_t len);
int  at24c02_i2c_read(uint8_t dev, uint8_t *buf, uint16_t len);
void at24c02_delay_ms(uint32_t ms);

#endif /* AT24C02_PORT_H */
