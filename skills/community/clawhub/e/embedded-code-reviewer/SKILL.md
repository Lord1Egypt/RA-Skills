---
displayName: 嵌入式C/C++代码审查器
name: embedded-code-reviewer
version: 1.2.7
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
python reviewer.py examples/sample_clean.c     # 随包干净示例首跑：0 问题退出码 0，验证环境正常
python reviewer.py main.c                    # 审用户自己的单文件（全规则）
python reviewer.py main.cpp                  # C++ 文件（轻量支持，含裸 new 检测）
python reviewer.py main.c high               # 只看高危
python reviewer.py --dir ./src               # 整个目录（.c/.h/.cpp/.hpp 全识别）
python reviewer.py --dir ./src all --html report.html   # 目录 + HTML 报告
```

exit code：0=无问题；1=发现问题；2=用法/内部错误；3=有文件被跳过或项目级扫描失败（分析不完整，不得当通过）。

想看问题检出效果可跑随包问题样例：`python reviewer.py examples/sample_issues.c`（**故意含越界 `strcpy` 与忙等代码，退出码 1 属预期**，代表成功检出风险而非脚本崩溃）。`examples/` 目录随包分发，无需自备 C 文件即可完成首次验证。

### AI 生成驱动专项审查（`--ai-driver`，opt-in）

审 AI 写的 MCU 外设驱动、初始化代码时加 `--ai-driver`（或 Python API `review_code(..., ai_driver=True)`）：

```bash
python reviewer.py examples/sample_clean.c --ai-driver     # 干净基准样例在该档下仍返回 0
```

追加 R101–R108 八维专项（不改变默认 27 条规则）：① 系列混淆与注释/代码不符（注释写 GPIOB 代码开 AFIO、CRL/CRH 跨系列混写）② BRR 普通除法 ③ 状态寄存器 `|=`（W1C 风险）④ 无超时 `while` 轮询 ⑤ I2C/SPI HAL 返回值丢弃与恒 `return 0` ⑥ `__disable_irq` 段内调延时/打印 ⑦ 低功耗前后 de-init/重初始化配对线索 ⑧ `assert` 内含函数调用副作用（NDEBUG 抹掉执行）与 `printf` 未确认重定向。
每条带 `dimension` 与 `evidence_level`（证据强度分级），完整判据与误报豁免口径见 `references/ai-driver-review-checklist.md`。该模式仍属静态线索，精确位域/W1C/别名语义须再用 SVD 对拍确认。

## 项目级检查（NVIC / DMA）

逐文件规则看不出的问题，用项目级检查补：

```bash
python reviewer.py --dir ./Core --nvic --freertos      # 中断优先级表 + FreeRTOS 约束
python reviewer.py --dir ./Core --dma --chip STM32F407 # DMA 流/通道冲突、宽度、循环回调、Cache
python reviewer.py --dir ./Core --nvic --dma --report-json report.json --sarif report.sarif
```

不自带 `./Core` 工程也能立刻复跑（用包内自带示例目录 `examples/`，在技能根目录直接执行）：

```bash
python reviewer.py examples/sample_clean.c          # 干净样例：退出码 0
python reviewer.py --dir examples --nvic --dma     # 包内示例目录：检出示例 medium 问题，退出码 1（属预期检出非报错）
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

## 报告与基线回读纪律（A1 / A15）

- **风险标签（A15）**：源码审查本身对 `.c`/`.h` 源文件为 `Read-Only`（绝不改用户源码）；`--json-out`/`--md-out` 写报告与 `--update-baseline` 写基线文件属 `Local-File-Write`（会覆盖同名旧文件，覆盖前先确认路径）。
- **A1 报告回读**：带 `--json-out`/`--md-out` 导出报告后，重新读取确认 JSON 可解析且 `issues` 列表完整、Markdown 非空，不能只看终端 stdout。
- **A1 基线回读闭环**：执行 `--update-baseline` 写入基线文件后，必须**不带** `--update-baseline` 立即重跑一次 `--baseline <路径>` 校验，确认返回退出码 0 且输出「新增 0」，证明基线文件可读、可匹配且未把刚写的新问题再次漏报/误报。
## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：以为默认运行 `reviewer.py` 就会做 AI 驱动八维审查，漏掉 R101–R108 结果（测试锁定未加 `--ai-driver` 时 `rule_id>=100` 的规则不出现）  
  **绕法**：AI 驱动专项审查默认关闭，必须显式加 `--ai-driver`；干净样例在开启该 flag 后仍返回退出码 0（`tests/test_ai_driver_review.py`）。
- **失效**：CI 门禁指定了不存在的 `--baseline` 文件，以为会按「全部视为新增问题」正常跑完，结果退出码 2 报「基线文件不存在」  
  **绕法**：基线不存在属用法错误（rc=2，非发现问题 rc=1）；首次建基线用 `--baseline <路径> --update-baseline` 生成并纳入版本管理（`tests/test_ci_scan.py`）。
- **失效**：基线按行号匹配时，只在源文件前面插入几行注释/空行就导致存量问题被误判为新增问题  
  **绕法**：需要抗行号位移时用 `--match file`（按文件+规则匹配，忽略行号变化，`test_ci_match_file_ignores_line_shift` 已验证）；同时核对 `--strict-root` 防止基线根路径串工程。
- **失效**：看到 DMA/中断静态告警（如 `DMA-NDTR-001`、`NVIC` 优先级）就直接改代码，没注意测试已排除合法模式（如 `NDTR=0` 不命中、HAL 回调闭环不报循环）  
  **绕法**：先读告警触发的具体模式与例外条件，确认不是合法配置再改；对 `--fail-on medium` 触发的 rc=1 与用法错误 rc=2 分开处理（`tests/test_project_scan.py`）。

## 能力边界

- **明确不做**：不替代编译器静态分析/形式化验证与真机运行调试，不保证零漏报零误报；未加 --ai-driver 时不执行 AI 驱动八维专项审查。
- **已知限制**：AI 驱动审查规则默认关闭，需显式开启；部分跨文件数据流与宏拼接上下文静态分析存在漏报或误报；CI 基线只屏蔽已录入的存量告警，基线缺失文件或路径根不一致时报用法错误 rc=2。
- **证据强度**：规则正误报、--ai-driver 开关、CI 基线与退出码语义经本地 45 项测试验证 [实测]；规则集覆盖范围未经第三方独立审核，不宣称已审核。

## 常见问题（误报与边界）

1. **跑完退出码是 1 是不是工具坏了？** 不是。退出码 1 表示扫描正常完成且检出了问题（CI 用来拦截问题代码）；退出码 0 才是零问题，2 是用法/内部错误，3 是分析不完整。先看 JSON 里 `success` 字段：`true` 即扫描正常完成。
2. **某条规则报得有道理但本场景可豁免怎么办？** 见 [误报与豁免指南](references/false-positive-guide.md)；合规映射查 [MISRA 对照](references/misra-mapping.md)，编译器差异查 [编译器差异坑清单](references/编译器差异坑清单.md)。
3. **历史遗留项目问题太多，CI 一上就被存量淹没？** 用 `scripts/ci_scan.py` 先 `--update-baseline` 收进基线，之后只拦新增问题（见上文 CI 集成小节）。
4. **C++ 文件支持到什么程度？** `.cpp/.cc/.cxx/.hpp/.hh` 做轻量检查（复用 C 规则 + 裸 `new` 检测），不做模板/重载语义分析，文档已如实标注边界。
