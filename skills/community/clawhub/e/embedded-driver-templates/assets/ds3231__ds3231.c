/**
 * ds3231.c - DS3231 RTC 时间编解码实现
 * 依据：DS3231 datasheet（寄存器 0x00-0x06：秒/分/时/星期/日/月/年，均为 BCD）
 *      秒寄存器 bit7 为 OSF 相关位；小时 bit6=12/24 制选择、bit5=PM（12 小时制下）
 */
#include "ds3231.h"
#include <stddef.h>

uint8_t ds3231_bcd2bin(uint8_t bcd)
{
    /* 不做掩码：各寄存器有效位不同（秒 7 位 / 时 6 位 / 月 5 位 / 年 8 位全用），
       统一掩 bit7 会把年份 0x99 解成 19。掩码由各调用点按寄存器定义做。 */
    return (uint8_t)((uint8_t)(bcd >> 4) * 10u + (uint8_t)(bcd & 0x0Fu));
}

uint8_t ds3231_bin2bcd(uint8_t bin)
{
    return (uint8_t)(((uint8_t)(bin / 10u) << 4) | (uint8_t)(bin % 10u));
}

int ds3231_validate(const ds3231_time_t *t)
{
    static const uint8_t mdays[12] = {31u, 28u, 31u, 30u, 31u, 30u,
                                      31u, 31u, 30u, 31u, 30u, 31u};
    if (t == 0)
        return -1;
    if (t->sec > 59)
        return -2;
    if (t->min > 59)
        return -3;
    if (t->hour > 23)
        return -4;
    if (t->day < 1 || t->day > 7)
        return -5;
    if (t->date < 1 || t->date > 31)
        return -6;
    if (t->month < 1 || t->month > 12)
        return -7;
    /* 2026-12-22 修（ClawHub 复审）：不只查 1..31，按月份校验真实天数
     * （4 月 31 日 / 2 月 30 日等非法日期一律拒绝；2000+year 年制，
     * year%4==0 即闰年）。 */
    {
        uint8_t dim = mdays[t->month - 1];
        if (t->month == 2u && (t->year % 4u) == 0u)
            dim = 29u;
        if (t->date > dim)
            return -6;
    }
    if (t->year > 99)
        return -8;
    return 0;
}

int ds3231_encode(const ds3231_time_t *t, uint8_t regs[7])
{
    int rc;

    if (regs == 0)
        return -1;
    rc = ds3231_validate(t);
    if (rc != 0)
        return rc;

    regs[0] = ds3231_bin2bcd(t->sec);
    regs[1] = ds3231_bin2bcd(t->min);
    regs[2] = ds3231_bin2bcd(t->hour);            /* bit6=0 → 24 小时制 */
    regs[3] = ds3231_bin2bcd(t->day);
    regs[4] = ds3231_bin2bcd(t->date);
    regs[5] = ds3231_bin2bcd(t->month);           /* bit7 世纪位写 0 */
    regs[6] = ds3231_bin2bcd(t->year);
    return 0;
}

int ds3231_decode(const uint8_t regs[7], ds3231_time_t *t)
{
    uint8_t h;
    int rc;

    if (regs == 0 || t == 0)
        return -1;

    /* 2026-12-22 修（ClawHub 复审）：除范围校验外，还要拒绝非法 BCD 半字节
     * （低半字节 A..F，如秒=0x1A 会被 bin2bcd 算成 20 并通过范围检查）。
     * 逐寄存器检查各自的掩码内半字节均为合法 BCD。 */
    {
        static const uint8_t masks[7] = {0x7Fu, 0x7Fu, 0x3Fu, 0x07u, 0x3Fu, 0x1Fu, 0xFFu};
        uint8_t i;
        for (i = 0u; i < 7u; i++) {
            uint8_t v = (uint8_t)(regs[i] & masks[i]);
            if (((v & 0x0Fu) > 9u) || (((v >> 4) & 0x0Fu) > 9u))
                return -11;
        }
    }

    t->sec = ds3231_bcd2bin((uint8_t)(regs[0] & 0x7Fu));
    t->min = ds3231_bcd2bin((uint8_t)(regs[1] & 0x7Fu));

    h = regs[2];
    if (h & 0x40u) {                              /* 12 小时制 */
        uint8_t h12 = ds3231_bcd2bin((uint8_t)(h & 0x1Fu));
        if (h12 == 0)
            h12 = 12;                             /* 12 点写作 12，不写作 0 */
        if (h & 0x20u)                            /* PM */
            t->hour = (uint8_t)((h12 == 12) ? 12 : (h12 + 12));
        else                                      /* AM */
            t->hour = (uint8_t)((h12 == 12) ? 0 : h12);
    } else {                                      /* 24 小时制 */
        t->hour = ds3231_bcd2bin((uint8_t)(h & 0x3Fu));
    }

    t->day = ds3231_bcd2bin((uint8_t)(regs[3] & 0x07u));
    t->date = ds3231_bcd2bin((uint8_t)(regs[4] & 0x3Fu));
    t->month = ds3231_bcd2bin((uint8_t)(regs[5] & 0x1Fu));
    t->year = ds3231_bcd2bin(regs[6]);

    rc = ds3231_validate(t);                      /* 坏数据（如 BCD 含 A-F）在这里被挡下 */
    return rc;
}

int ds3231_write_time(const ds3231_time_t *t)
{
    uint8_t buf[8];
    int rc;

    rc = ds3231_encode(t, &buf[1]);
    if (rc != 0)
        return rc;
    buf[0] = DS3231_REG_SEC;                      /* 起始寄存器指针 */
    if (ds3231_i2c_write(DS3231_ADDR_W, buf, (uint16_t)sizeof(buf)) != 0)
        return -9;
    return 0;
}

int ds3231_read_time(ds3231_time_t *t)
{
    uint8_t ptr = DS3231_REG_SEC;
    uint8_t buf[7] = {0};          /* 清零：port 层若返回成功却没填满，也不会解出垃圾时间 */

    if (t == 0)
        return -1;
    if (ds3231_i2c_write(DS3231_ADDR_W, &ptr, 1) != 0)
        return -9;
    /* 必须 burst read 7 字节：逐字节读会在秒进位瞬间读到跨秒混合值 */
    if (ds3231_i2c_read(DS3231_ADDR_R, buf, (uint16_t)sizeof(buf)) != 0)
        return -10;
    return ds3231_decode(buf, t);
}
