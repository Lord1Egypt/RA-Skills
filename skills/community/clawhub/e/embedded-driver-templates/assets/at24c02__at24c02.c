/**
 * at24c02.c - AT24C02 I2C EEPROM 写入助手实现
 * 依据：AT24C02 datasheet（2Kbit / 页 8 字节 / twr 5ms max / 器件地址 1010+A2A1A0）
 */
#include "at24c02.h"
#include <stddef.h>

uint8_t at24c02_dev_addr(uint8_t a2a1a0)
{
    return (uint8_t)((0x50u | (a2a1a0 & 0x07u)) << 1);
}

uint8_t at24c02_dev_addr_read(uint8_t a2a1a0)
{
    return (uint8_t)(at24c02_dev_addr(a2a1a0) | 0x01u);
}

uint16_t at24c02_wrap(uint16_t addr)
{
    return (uint16_t)(addr & (AT24C02_SIZE - 1));
}

int at24c02_validate(uint16_t addr, uint16_t len)
{
    if (len == 0)
        return -1;
    if ((uint32_t)addr + (uint32_t)len > (uint32_t)AT24C02_SIZE)
        return -2;
    return 0;
}

int at24c02_split_write(uint16_t addr, uint16_t len,
                        at24c02_chunk_t *out, int max_chunks)
{
    uint16_t a, remaining;
    int n = 0;

    if (out == 0 || max_chunks <= 0)
        return -1;
    {
        int rc = at24c02_validate(addr, len);
        if (rc != 0)
            return rc;
    }

    a = addr;
    remaining = len;
    while (remaining > 0) {
        uint16_t room = (uint16_t)(AT24C02_PAGE_SIZE - (a % AT24C02_PAGE_SIZE));
        uint8_t take = (uint8_t)((remaining < room) ? remaining : room);

        if (n >= max_chunks)
            return -3;
        out[n].addr = a;
        out[n].len = take;
        n++;
        a = (uint16_t)(a + take);
        remaining = (uint16_t)(remaining - take);
    }
    return n;
}

uint32_t at24c02_write_time_ms(int chunks)
{
    if (chunks <= 0)
        return 0u;
    return (uint32_t)chunks * (uint32_t)AT24C02_PAGE_WRITE_MS;
}

int at24c02_write(uint16_t addr, const uint8_t *buf, uint16_t len, uint8_t a2a1a0)
{
    /* 256 字节 / 8 = 32 段是理论上限，留 4 段余量防止将来改页大小 */
    at24c02_chunk_t ch[AT24C02_SIZE / AT24C02_PAGE_SIZE + 4];
    uint8_t frame[1 + AT24C02_PAGE_SIZE];
    uint8_t dev = at24c02_dev_addr(a2a1a0);
    uint16_t off = 0;
    int n, i;

    if (buf == 0)
        return -1;
    n = at24c02_split_write(addr, len, ch, (int)(sizeof(ch) / sizeof(ch[0])));
    if (n < 0)
        return n;

    for (i = 0; i < n; i++) {
        int k;
        frame[0] = (uint8_t)(ch[i].addr & 0xFFu);   /* 24C02 子地址只有 1 字节 */
        for (k = 0; k < (int)ch[i].len; k++)
            frame[1 + k] = buf[off + (uint16_t)k];
        if (at24c02_i2c_write(dev, frame, (uint16_t)(1 + ch[i].len)) != 0)
            return -4;
        off = (uint16_t)(off + ch[i].len);
        at24c02_delay_ms(AT24C02_PAGE_WRITE_MS);    /* 不等 twr 就是丢写 */
    }
    return n;
}

int at24c02_read(uint16_t addr, uint8_t *buf, uint16_t len, uint8_t a2a1a0)
{
    uint8_t ptr;
    int rc;

    if (buf == 0)
        return -1;
    rc = at24c02_validate(addr, len);
    if (rc != 0)
        return rc;

    ptr = (uint8_t)(addr & 0xFFu);                  /* 先写字地址设指针 */
    if (at24c02_i2c_write(at24c02_dev_addr(a2a1a0), &ptr, 1) != 0)
        return -4;
    /* 顺序读不受页边界限制（芯片内部地址自动递增） */
    if (at24c02_i2c_read(at24c02_dev_addr_read(a2a1a0), buf, len) != 0)
        return -5;
    return 0;
}
