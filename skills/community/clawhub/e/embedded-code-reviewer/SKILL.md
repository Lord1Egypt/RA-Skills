---
displayName: 嵌入式C/C++代码审查器
name: embedded-code-reviewer
version: 1.2.6
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
description: Static code review engine for embedded C/C++ with 28 rules covering ISR safety, volatile, bounds and overflow. MISRA-mapped findings with fix advice and HTML report.
license: MIT-0
examples_en:
  - Review this interrupt handler for me
  - Would this pass MISRA?
  - Firmware occasionally hangs, review the code first
---


# 嵌入式代码审查

给嵌入式 C 代码做"体检"：不用编译、不用装工具链，喂一段代码进来，按高危/中危/低危分级输出问题清单，每条带位置、原因、修复建议和 MISRA C:2012 规则编号引用。

## 什么场景该用它

- **中断里埋雷**：ISR 里调 `HAL_Delay`/`printf`/`vTaskDelay`，现场就是随机死机、-hardfault，编译器一个警告都不给——规则 1/7/16/22 专抓这类
- **抢不出来的玄学 bug**：中断和主循环共享的变量忘加 `volatile`，开优化后主循环永远读不到新值——规则 2 覆盖 =/++/--/复合赋值全部写法
- **过 MISRA/功能安全审查**：每条问题附 MISRA C:2012 编号引用（经 IAR C-STAT/Klocwork/Parasoft 多源核实，无杜撰编号）
- **接手陌生工程**：`--dir` 批量扫描整个目录，HTML 报告一图看懂哪里最烂

## 30 秒看效果

喂入一段真实风格的定时器中断代码：

```c
volatile uint32_t g_adc_raw;
uint8_t g_frame_ready;
void TIM1_IRQHandler(void) {
    HAL_Delay(5);                       // ← 想等 ADC 稳定
    g_adc_raw = ADC1->DR;
    g_frame_ready++;                    // ← 主循环会读它
    uint8_t buf[4];
    buf[5] = 1;                         // ← 手滑
    int total = g_adc_raw * 4096;
    switch (g_frame_ready) { case 1: break; }
    vTaskDelay(10);
}
```

审查输出（**评分 66/100**，4 高危 2 低危）：

| 规则 | 级别 | 位置 | 问题 | MISRA |
|------|------|------|------|-------|
| R2 | 🔴 高危 | L2 | 中断共享变量 `g_frame_ready` 未加 volatile（`g_adc_raw` 已有则豁免） | — |
| R1 | 🔴 高危 | L4 | ISR 中使用阻塞函数 HAL_Delay——中断里卡 5ms，全系统中断延迟被拖死 | — |
| R3 | 🔴 高危 | L8 | 数组 `buf` 索引 5 越界（声明大小 4），踩坏栈上相邻内存 | R18.1, R1.3 |
| R16 | 🔴 高危 | L11 | ISR 中调用 FreeRTOS 阻塞 API vTaskDelay（应改用 FromISR 变体） | — |
| R12 | 🟢 低危 | L9 | 变量 total 定义后未使用 | — |
| R15 | 🟢 低危 | L10 | switch 缺少 default 分支 | R16.4 |

## 快速上手

**Agent 调用**（本 skill 场景）：提供 `file_path`（文件）、`dir`（目录递归）或 `code`（粘贴代码）任一，可选 `rules: all/high/medium/low`。

**命令行**：

```bash
python reviewer.py main.c                    # 单文件全规则
python reviewer.py main.cpp                  # C++ 文件（轻量支持，含裸 new 检测）
python reviewer.py main.c high               # 只看高危
python reviewer.py --dir ./src               # 整个目录（.c/.h/.cpp/.hpp 全识别）
python reviewer.py --dir ./src all --html report.html   # 目录 + HTML 报告
```

exit code：0=无问题；1=发现问题；2=用法/内部错误；3=有文件被跳过或项目级扫描失败（分析不完整，不得当通过）。

## 项目级检查（NVIC / DMA）

逐文件规则看不出的问题，用项目级检查补：

```bash
python reviewer.py --dir ./Core --nvic --freertos      # 中断优先级表 + FreeRTOS 约束
python reviewer.py --dir ./Core --dma --chip STM32F407 # DMA 流/通道冲突、宽度、循环回调、Cache
python reviewer.py --dir ./Core --nvic --dma --report-json report.json --sarif report.sarif
```

| 规则 | 级别 | 判据 |
|---|---|---|
| NVIC-GRP-001 | 高 | 同一工程多处设置不同优先级分组 |
| NVIC-RTOS-001 | 高/低 | SysTick/PendSV/SVC 优先级高于 `configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY`；若工程启动调度器且赋值在应用层，降「低」（FreeRTOS 端口会覆盖） |
| NVIC-RTOS-002 | 高 | 调用 `...FromISR` 的中断优先级过高；支持 HAL 回调 `->Instance` 映射与 CMSIS-RTOS2 `osMessageQueuePut` 等 ISR-safe API |
| NVIC-HANDLER-001 | 低 | 扫描范围内未找到 handler 实现（可能在库/未扫描目录；支持 `#ifdef/#else` 分支多个 handler 名、宏别名双向识别） |
| NVIC-PRIO-001 | 提示 | 多个中断使用相同抢占/子优先级（按组一条，列出全部中断） |
| DMA-CONFLICT-001 | 高 | 同一控制器同一流/通道被多个 handle 占用 |
| DMA-ALIGN-001 | 高 | PSIZE/MSIZE 与外设寄存器宽度不一致 |
| DMA-CIRC-001 | 低 | 循环模式但扫描范围内未见 `*CpltCallback`；轮询读取可忽略，中断驱动需双缓冲 |
| DMA-CACHE-001 | 中 | 启用 D-Cache 但未见 DMA 缓冲的 Cache 维护（标「需实测」） |

> 给不出 `file:line` 的项不报；宏/条件编译无法确定时置信度降为「推断」；未收录芯片不猜 DMA 映射。

CI 门禁（只拦新增，基线吸收已知）：

```bash
# 1) 首次：把现有问题收进基线

python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --update-baseline
# 2) CI：只拦新增的 medium 及以上；退出码 0=通过 1=有新增 2=用法错误
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json
# 行号经常变动的工程可按「规则+文件」匹配；也可只拦 high
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --match file --fail-on high
# 默认只看 NVIC-*/DMA-* 项目级；要把逐文件通用规则也纳入，显式加 --all-rules
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --all-rules
# 基线 root 与工程名不一致时，严格模式直接报错
python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --strict-root
```

真实工程验证（2026-12-02）：STM32G4 MCSDK 工程 `Src` 17 个文件，0 条高/中危；4 个 handler 通过 `#define TIMx_UP_M1_IRQHandler TIM1_UP_TIM16_IRQHandler` 这类宏别名实现，已识别，不再误报为「未实现」。

真实工程验证（2026-12-03）：H7/H5 与开源工程暴露并修掉 4 个解析缺陷——① handle 声明与 `.Instance` 相距 >3000 字符时漏识别（CubeMX 常见），改为搜索声明后全文；② CMSIS 头里的 `SCB_InvalidateDCache` 函数定义被误当作工程已做维护（导致 Cache 规则永不触发），DMAMUX/错误回调检测也受 HAL 头污染，统一排除 `Drivers/CMSIS/HAL/Middlewares`；③ H5 链表 DMA（`HAL_DMAEx_List_*`）请求写在 `NodeConfig.Init.Request`，不再误报 handle 缺 Request；④ `DMA_MEMORY_TO_MEMORY` 不需要外设请求位，不再误报。样本：ST 官方 H743 `DMA_FIFOMode`（有 `SCB_InvalidateDCache`，真阴性）、VNA（F7，D-Cache+DMA，无维护，报 `requires_test`）、本机 H7 RS485 与 H5 `DMA_LinkedList`/`ADC_MultiChannelSingleConversion`（0 误报）。

## 按问题翻哪一份

27 条规则在下面速查表里；想深究某一条、或觉得「它报错了」，去分册：

| 你在做什么 | 读哪 | 那份给什么 |
|---|---|---|
| 先看这工具能查什么 | 下面「检测规则速查」 | 27 条一句话判据 + 级别 |
| 报告说我有问题，我认为是误报 | [误报边界](references/false-positive-guide.md) 第二节 | 逐条列「会误报的形态 / 必须改的形态 / 已内建豁免的形态」 |
| 想知道某条规则到底怎么判 | [误报边界](references/false-positive-guide.md) 第三节 | 五条最易争议规则的详解与判断标准 |
| 想合规/过审 | [MISRA 映射](references/misra-mapping.md) | 每条规则对应的 MISRA C:2012 条款 |
| 同一份代码 GCC 过了 Keil AC6/IAR 炸了 | [编译器差异](references/编译器差异坑清单.md) | 17 条三家编译器差异：结构体对齐/char 符号性/位域布局/严格别名/空循环被删/浮点 printf，每条给踩坑现象与规避写法 |
| 要接 CI 门禁 | 下面「快速上手」+ `high` 档 | 只报高危，误报率最低 |

## 审查结论怎么给（证据矩阵）

审查最容易出的问题不是漏报，是**报了但用户不认**——三条里两条是误报，之后真问题也没人看。
所以每条结论都要能对上证据：

| 你要下的结论 | 必须有 | 不算 |
|---|---|---|
| 「这段代码安全」 | `all` 档跑完零 issue + 人工核对过 ISR 调用链（工具只看直接调用） | 只跑 `high` 档没报就说安全 |
| 「这个高危必须改」 | 报告里的行号 + 具体越界/溢出原因 | 只给规则名「违反了 R3」 |
| 「这是误报」 | 在分册第二节的豁免表里找到对应形态 | 「我觉得没问题」 |
| 「改完干净了」 | 改前改后各跑一次，issue 数只减不增 | 只看最后一次输出 |
| 「可以接 CI」 | `high` 档在历史代码上跑过，确认误报可接受 | 拿 `all` 档误报一堆就上流水线 |

**一条铁律**：报告没给行号和原因的问题，不要转给用户——那是把噪声当交付。

## 检测规则速查（27 条）

| # | 级别 | 规则 | 一句话 |
|---|------|------|--------|
| 1 | 🔴 | ISR阻塞调用 | ISR 里调 HAL_Delay/printf/malloc/free |
| 2 | 🔴 | 共享变量缺 volatile | 中断↔主循环共享变量，覆盖全部写法，含数组元素 |
| 3 | 🔴 | 数组越界 | 变量索引无边界检查、循环 `i<=N` off-by-one（识别循环头豁免） |
| 4 | 🔴 | 硬编码寄存器值 | 裸数字直写寄存器（#define 封装豁免） |
| 16 | 🔴 | FreeRTOS API in ISR | 调任务级 API（FromISR 变体不报） |
| 19 | 🔴 | 寄存器指针解引用 | `*(volatile uint32_t*)0x40000000` |
| 22 | 🔴/🟢 | RT-Thread API in ISR | 挂起类/内存类/对象创建类 high；timeout=0 试探型 low；release/send 合法不报 |
| 5 | 🟡 | 临界区未配对 | __disable_irq 后未开中断 |
| 6 | 🟡 | 整数溢出 | 乘法无范围检查（含 return 表达式） |
| 7 | 🟡 | ISR 中浮点运算 | 惰性压栈开销 |
| 8 | 🟡 | malloc 未判空 | 动态分配后不检查 NULL |
| 10 | 🟡 | 浮点 == 比较 | 应改范围判断 |
| 11 | 🟡 | sprintf 溢出风险 | 应改 snprintf |
| 17 | 🟡 | 大局部数组 | 局部数组累计 ≥512B 耗任务栈 |
| 18 | 🟡 | 递归函数 | 无 MMU 的 MCU 上栈溢出风险 |
| 20 | 🟡 | 裸 int 位域 | 符号性实现定义（C99 6.7.2.5） |
| 21 | 🟡 | 宏副作用 | `#define NEXT(n) ((n)++)` 类陷阱宏（豁免口径经语料校准） |
| 23 | 🟡 | C++ 裸 new | 非放置形态 `new`（禁异常环境致命），仅扫 .cpp/.hpp |
| 9 | 🟢 | 硬编码延时 | 主流程延时（ISR 内由 R1 覆盖） |
| 12 | 🟢 | 未使用变量/函数 | 定义后未引用 |
| 13 | 🟢 | 魔术数字 | 裸数字（下标/实参豁免） |
| 14 | 🟢 | 函数缺注释 | 非 static 函数（CubeMX 生成函数豁免） |
| 15 | 🟢 | switch 缺 default | — |
| 24 | 🟢 | 十六进制字面量缺 u/U 后缀 | ≥`0x80000000` 且参与运算（MISRA C:2012 R7.2 轻量口径） |
| 25 | 🔴 | 除数为零 | 除法/取模除数为常量 0（C11 6.5.5 未定义，Cortex-M 上 UsageFault/HardFault） |
| 26 | 🔴 | memcpy 长度超限 | memcpy/memset 等长度实参超过目标数组大小（sizeof(更大数组) 同抓） |
| 27 | 🟡 | 数组形参 sizeof | 形参数组被调整为指针，sizeof 得到 4/8（C99 6.7.5.3） |

## 输出

JSON：`summary{high,medium,low,total}` + `issues[]{rule_id,severity,line,title,description,suggestion,misra,misra_refs}` + 评分（100 分起，高危-8/中危-4/低危-1）。`--dir` 模式额外含 `top5_files` 与每文件明细；`--html` 时 JSON 中 `html_report` 字段指向生成的报告文件；`--report-json` 写统一证据报告（`etk-report/1.0`，含置信度与未验证项），`--sarif` 写 SARIF 2.1.0。

## 可靠性与已知边界

- **120 项测试断言**（tests/test_reviewer.py）全部通过，含每条规则正反例与 MISRA 映射断言
- 已知残留（有意取舍，非缺陷）：规则 3 全小写枚举常量下标仍报；规则 21 不扫 #define 续行、CMSIS 无前缀寄存器宏残留个位数命中；规则 20 按缩量口径 stdint 位域不报
- 不替代编译器警告与专业静态分析工具（PC-lint/Coverity）；MISRA 映射供合规参考，正式合规请用正式工具复核
