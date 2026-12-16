# 可复用组件清单

> 给 AI 看的"已有轮子"清单。规则文件里写"优先复用组件"，但 AI 不知道你有什么组件——
> 这份清单就是答案。**新增公共组件时同步更新本文件**，否则清单失效，AI 继续重复造。

格式：每个组件 1-3 行，写清头文件路径、核心接口、适用场景、不适用场景。

## 环形缓冲区
- 头文件：`driver/ringbuf.h`
- 接口：`ringbuf_init / ringbuf_push / ringbuf_pop / ringbuf_len`
- 适用：UART/DMA 不定长接收、字节流缓存；**中断与主循环之间传递必须先关中断或加锁**
- 不适用：需要按帧结构随机访问的场景 -> 用 `proto_frame_t`

## CRC 校验
- 头文件：`driver/crc.h`
- 接口：`crc32_calc(buf, len)` / `crc16_calc(buf, len)`
- 适用：升级包完整性、协议帧校验
- 不适用：加密签名场景

## 软件定时器
- 头文件：`service/soft_timer.h`
- 接口：`soft_timer_create(period_ms, cb)` / `soft_timer_cancel(id)`
- 适用：周期性任务、去抖、超时判定；**回调在定时器任务上下文，不执行阻塞操作**
- 不适用：硬实时 < 1ms 的时序 -> 用硬件定时器中断

## 有限状态机框架
- 头文件：`service/fsm.h`
- 接口：`FSM_DEFINE(name, states, events)` / `fsm_dispatch(fsm, ev)`
- 适用：协议解析、按键、流程控制；每个状态必须有默认转移分支
- 不适用：简单 if-else 能覆盖的两状态开关

## 日志
- 头文件：`service/log.h`
- 接口：`LOG_E/LOG_W/LOG_I/LOG_D(fmt, ...)`
- 适用：所有日志输出；**禁止直接用 printf**
- 不适用：ISR 内打日志（需走缓存队列延迟输出）

## 错误码
- 头文件：`service/err.h`
- 接口：`err_t` / `ERR_OK` / `ERR_BUSY` / `ERR_TIMEOUT` / `ERR_PARAM`
- 适用：所有对外接口返回值
- 不适用：内部 static 辅助函数（可返回 bool，但需注释说明）

<!-- 复制上面任一条目，补上你们项目自己的组件。至少覆盖：协议解析、命令分发、
     OTA、按键、传感器驱动。留空的位置 = AI 会自己造轮子的位置。 -->
