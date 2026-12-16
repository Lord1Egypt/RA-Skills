## 运行环境
<!-- 填真实芯片/资源，纠正模型"默认在 PC 上开发"的倾向 -->
- MCU: <型号>，RAM <N>KB，Flash <N>KB
- RTOS: <名称与版本或"无">，编译器: <名称与版本>，C 标准: C99/C11
- 看门狗超时: <N>ms；任何阻塞超过此值都会复位

## 硬性禁止
<!-- 违反后果严重，必须明确写；用祈使句，不用"尽量/建议" -->
- 禁止 malloc/free/calloc/realloc，所有内存静态分配
- 禁止在 ISR 中调用任何可能阻塞的接口（含 HAL_Delay/printf/xQueueSend 非 FromISR 版）
- App 层禁止直接 include 任何 HAL/寄存器头文件，只能调用 HAL 层封装接口
- 禁止使用 printf，日志统一使用 LOG_E/LOG_W/LOG_I
- 禁止引入未经评审的第三方库；声称"已有组件"前先查 component-catalog.md
- 禁止 AI 修改已有头文件的对外接口；认为需要改时只提建议，走单独评审

## 项目约定
- 函数命名：模块名_动作，如 uart_send、sensor_read
- 所有对外接口返回 err_t，成功为 ERR_OK；出错不 assert、不静默
- 数据类型：固定宽度类型（uint8_t/uint16_t/uint32_t），不用裸 int/long 表示位宽
- 文件头模板：@brief / @note（线程安全、是否可在 ISR 调用、阻塞性）/ 作者 / 版本
- 复用清单：docs/component-catalog.md 中已有组件优先，禁止重复实现

## 分层与依赖
- 依赖方向单向：App -> Service -> HAL -> Driver，禁止反向与跨层直接依赖
- 每层可依赖自己与下游层，具体允许矩阵见 config/layers.json
- 越层依赖由 check_layers.py 在提交时自动拦截

## AI 协作约定
- 提问前贴本规则文件 + 相关头文件 + 一个风格良好的同类模块作为范例
- 贴出运行上下文（任务/中断/初始化）与资源约束（栈深/时序）
- 提交说明标注 AI 参与程度："AI 生成+人工改边界" / "AI 辅助补全" / "人工主导"
- 谁提交谁负责：讲不清每段代码为什么这样写，不允许提交
- 生成后必跑：reviewer.py（死机风险）-> register-verify（寄存器写入）-> check_layers（越层）
