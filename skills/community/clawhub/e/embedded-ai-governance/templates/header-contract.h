/**
 * @file     uart.h
 * @brief    对外接口示例 —— 头文件由人设计与评审，AI 只填 .c 实现
 * @note     本文件是"接口契约"模板：注释里的约束就是给 AI 的实现要求。
 *           不同模型写出的实现细节可以不同，但对外的行为必须一致。
 *
 * 使用纪律：
 *   1. 接口注释写清 4 件事：阻塞性、线程安全、ISR 可否调用、满/错时返回值
 *   2. 禁止 AI 修改本文件的对外接口；需要改只提建议，走单独评审流程
 *   3. AI 填 .c 时不知道这些注释 = 它必然自己猜 -> 猜错就是隐患
 */

#ifndef UART_H
#define UART_H

#include <stdint.h>
#include "service/err.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief  写入一帧数据到发送缓冲区
 * @note   线程安全：任务上下文中可并发调用；**禁止在 ISR 中调用**
 * @note   非阻塞：缓冲区满时立即返回 ERR_BUSY，不等待
 * @param  id  串口号，取值见 uart_id_t
 * @param  buf 数据首地址，非 NULL
 * @param  len 字节数，0 < len <= UART_TX_BUF_SIZE
 * @return ERR_OK / ERR_PARAM / ERR_BUSY
 */
err_t uart_write(uart_id_t id, const uint8_t *buf, uint16_t len);

/**
 * @brief  从接收缓冲区取一帧（由 ringbuf 组件承载）
 * @note   可在任务中调用；**可在 ISR 中调用，但必须走 FromISR 版本内部实现**
 * @note   非阻塞：无数据时立即返回 ERR_EMPTY
 */
err_t uart_read(uart_id_t id, uint8_t *buf, uint16_t *len);

#ifdef __cplusplus
}
#endif

#endif /* UART_H */
