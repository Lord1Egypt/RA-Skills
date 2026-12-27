/**
 * ds3231.h - DS3231 高精度 RTC 时间编解码（可移植版）
 *
 * 适用：任何 MCU/PC，只需在 ds3231_port.h 提供 I2C 读写
 * 特性：C99、无动态内存；BCD 转换/时间校验/12-24 小时制解码全为纯函数（PC 可单元测试）
 *
 * 核心知识（新手最常翻车的地方）：
 *   - 寄存器是 **BCD 不是二进制**：0x23 表示 23 点，不是 35 点
 *   - 小时寄存器 bit6 是 12/24 制标志：bit6=1 为 12 小时制，此时 bit5 是 PM 标志
 *   - 秒寄存器 bit7 在 DS3231 里是 OSF（振荡器停振标志）的镜像位置之一，
 *     读秒后必须 &0x7F，否则偶发读到 128 秒
 *   - 世纪位在月寄存器 bit7，2000 年后一般不用；本驱动编码时置 0
 *   - 上电后 OSF=1 表示时间不可信，必须先校时再清 OSF（本驱动不含状态寄存器操作）
 *
 * 用法：
 *   ds3231_time_t t = {0, 30, 14, 2, 15, 6, 26};   // 14:30:00 周二 2026-06-15
 *   uint8_t regs[7];
 *   if (ds3231_encode(&t, regs) == 0) ds3231_write_time(regs);
 *
 * 验证记录：见本目录 meta.json
 */
#ifndef DS3231_H
#define DS3231_H

#include <stdint.h>

/* ---- 移植适配层：在 ds3231_port.h 中实现 ---- */
#include <ds3231_port.h>   /* 提供 ds3231_i2c_write / ds3231_i2c_read */

#define DS3231_ADDR_W       0xD0u   /* 器件地址 0b1101000，写 */
#define DS3231_ADDR_R       0xD1u   /* 读 */
#define DS3231_REG_SEC      0x00u

/* 时间为二进制（非 BCD），便于直接参与运算 */
typedef struct {
    uint8_t sec;    /* 0-59 */
    uint8_t min;    /* 0-59 */
    uint8_t hour;   /* 0-23（24 小时制） */
    uint8_t day;    /* 1-7，星期（1=用户定义的周一…7=周日，芯片只存序号不做语义） */
    uint8_t date;   /* 1-31 */
    uint8_t month;  /* 1-12 */
    uint8_t year;   /* 0-99，对应 2000-2099 */
} ds3231_time_t;

/* BCD <-> 二进制。不做掩码——各寄存器有效位不同，掩码由调用点按寄存器定义做
 * （秒/分 0x7F、时 0x3F、星期 0x07、日 0x3F、月 0x1F、年 8 位全用） */
uint8_t ds3231_bcd2bin(uint8_t bcd);
uint8_t ds3231_bin2bcd(uint8_t bin);

/* 字段合法性校验（含月份天数与闰年）。合法返回 0，否则返回负错误码：
 * -1 空指针 / -2 秒 / -3 分 / -4 时 / -5 星期 / -6 日(含月份天数) / -7 月 / -8 年 / -11 非法 BCD */
int ds3231_validate(const ds3231_time_t *t);

/* 编码为 7 字节寄存器内容（regs[0..6] = 秒分时星期日月年）。成功返回 0 */
int ds3231_encode(const ds3231_time_t *t, uint8_t regs[7]);

/* 从 7 字节寄存器解码，自动处理 12/24 小时制。成功返回 0 */
int ds3231_decode(const uint8_t regs[7], ds3231_time_t *t);

/* 实际读写（需要硬件） */
int ds3231_write_time(const ds3231_time_t *t);
int ds3231_read_time(ds3231_time_t *t);

#endif /* DS3231_H */
