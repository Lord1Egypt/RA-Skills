#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

/* 随包干净示例：零问题基准文件，首胜跑通退出码 0。 */
typedef struct {
    uint8_t buf[16];
    size_t head;
    size_t tail;
} ring_t;

/**
 * @brief 计算单字节 CRC8（多项式 0x07）
 * @param crc  上一字节 CRC 累加值
 * @param data 当前输入字节
 * @return 更新后的 CRC8 值
 */
static uint8_t crc8_byte(uint8_t crc, uint8_t data)
{
    uint8_t i;
    crc ^= data;
    for (i = 0U; i < 8U; i++) {
        crc = (crc & 0x80U) ? (uint8_t)((crc << 1U) ^ 0x07U) : (uint8_t)(crc << 1U);
    }
    return crc;
}

/**
 * @brief 计算字节帧的简单双 CRC8 校验值
 * @param data 输入缓冲区指针（len 为 0 时可为 NULL）
 * @param len  缓冲区字节数
 * @return 16 位组合校验值
 */
uint16_t sample_crc16_frame(const uint8_t *data, size_t len)
{
    size_t i;
    uint8_t crc_lo = 0xFFU;
    uint8_t crc_hi = 0xFFU;
    if ((data == NULL) && (len > 0U)) {
        return 0U;
    }
    for (i = 0U; i < len; i++) {
        crc_lo = crc8_byte(crc_lo, data[i]);
        crc_hi ^= crc_lo;
    }
    return (uint16_t)(((uint16_t)crc_hi << 8U) | crc_lo);
}

/**
 * @brief 向环形缓冲区压入一个字节（满时拒绝写入）
 * @param r        环形缓冲区结构体指针
 * @param byte_val 待写入字节
 * @return true 写入成功；false 参数为空或缓冲区已满
 */
bool ring_push(ring_t *r, uint8_t byte_val)
{
    size_t next;
    if (r == NULL) {
        return false;
    }
    next = (r->head + 1U) % sizeof(r->buf);
    if (next == r->tail) {
        return false;
    }
    r->buf[r->head] = byte_val;
    r->head = next;
    return true;
}
