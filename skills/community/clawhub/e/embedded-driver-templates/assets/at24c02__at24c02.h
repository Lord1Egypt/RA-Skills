/**
 * at24c02.h - AT24C02 I2C EEPROM 写入助手（可移植版）
 *
 * 适用：任何 MCU/PC，只需在 at24c02_port.h 提供 I2C 读写与延时
 * 特性：C99、无动态内存；分页切分/地址换算/写周期估算全为纯函数（PC 可单元测试）
 *
 * 核心知识（新手最常翻车的地方）：
 *   - **页写会回卷**：24C02 页大小 8 字节，跨页写时地址在页内回卷，
 *     多出来的字节覆盖页首 —— 一次写 12 字节从 0x00 开始，结果是后 4 字节盖掉了前 4 字节
 *   - 每次页写后必须等 twr（最大 5ms）才能发下一次，不等就丢写（表现为"偶尔写不进去"）
 *   - 器件地址 = 0b1010 A2 A1 A0，读地址最低位为 1
 *
 * 用法：
 *   at24c02_chunk_t ch[32];
 *   int n = at24c02_split_write(6, 12, ch, 32);   // 自动切成 2 段：6..7 与 8..15
 *   for (i = 0; i < n; i++) at24c02_write(ch[i].addr, buf + off, ch[i].len);
 *
 * 验证记录：见本目录 meta.json
 */
#ifndef AT24C02_H
#define AT24C02_H

#include <stdint.h>

/* ---- 移植适配层：在 at24c02_port.h 中实现 ---- */
#include <at24c02_port.h>   /* 提供 at24c02_i2c_write / at24c02_i2c_read / at24c02_delay_ms */

#define AT24C02_SIZE            256     /* 2Kbit = 256 字节 */
#define AT24C02_PAGE_SIZE       8       /* 24C02 页大小 8 字节 */
#define AT24C02_PAGE_WRITE_MS   5       /* twr 最大 5ms（datasheet） */

/* 一次页写覆盖的范围 */
typedef struct {
    uint16_t addr;      /* 起始地址 */
    uint8_t  len;       /* 本段长度（≤ AT24C02_PAGE_SIZE） */
} at24c02_chunk_t;

/* 器件地址（8 位写地址）。a2a1a0 为引脚电平，取低 3 位。 */
uint8_t at24c02_dev_addr(uint8_t a2a1a0);

/* 读地址（最低位为 1） */
uint8_t at24c02_dev_addr_read(uint8_t a2a1a0);

/* 芯片内部地址回卷：24C02 只认低 8 位 */
uint16_t at24c02_wrap(uint16_t addr);

/* 区间合法性：addr+len 不越界且 len>0。合法返回 0，否则返回负错误码。 */
int at24c02_validate(uint16_t addr, uint16_t len);

/* 把一次写切成不跨页的段。返回段数，失败返回负错误码。
 * out 容量不足返回 -3（段数上限 = (len / PAGE) + 2）。 */
int at24c02_split_write(uint16_t addr, uint16_t len,
                        at24c02_chunk_t *out, int max_chunks);

/* 按段数估算最短完成时间（每段一个 twr） */
uint32_t at24c02_write_time_ms(int chunks);

/* 实际读写（需要硬件）。内部按段切分并逐段等待 twr。 */
int at24c02_write(uint16_t addr, const uint8_t *buf, uint16_t len, uint8_t a2a1a0);
int at24c02_read(uint16_t addr, uint8_t *buf, uint16_t len, uint8_t a2a1a0);

#endif /* AT24C02_H */
