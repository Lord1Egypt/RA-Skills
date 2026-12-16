# 故障寄存器：CFSR / HFSR / BFAR / MMFAR 逐位判读

HardFault 的现场全在这几个寄存器里。**先读它们，再谈原因**。

## 一、读哪个

| 寄存器 | 地址（SCB） | 作用 |
|---|---|---|
| CFSR | 0xE000ED28 | 可配置故障状态（总线/存储器管理/用法） |
| HFSR | 0xE000ED2C | 硬故障状态 |
| MMFAR | 0xE000ED34 | 存储器管理故障地址 |
| BFAR | 0xE000ED38 | 总线故障地址 |
| SHCSR | 0xE000ED24 | 各故障是否被使能 |

CFSR 是 32 位，实际由三个 8 位子寄存器拼成：

| 位段 | 名称 | 偏移 |
|---|---|---|
| [7:0] | MMFSR 存储器管理故障 | 0xE000ED28 |
| [15:8] | BFSR 总线故障 | 0xE000ED29 |
| [23:16] | UFSR 用法故障 | 0xE000ED2A |

## 二、逐位含义与处置

### 2.1 MMFSR（存储器管理故障，多与 MPU 配置、栈越界有关）

| 位 | 名称 | 含义 | 常见真因 |
|---|---|---|---|
| 0 | IACCVIOL | 取指违反访问权限 | MPU 把代码区设成不可执行（XN），或跳进只读区执行 |
| 1 | DACCVIOL | 取数/存数违反访问权限 | MPU 区域权限写反（该 RW 的设成 RO）、外设区未开可写 |
| 3 | MUNSTKERR | 异常返回时出栈失败 | 异常压栈后栈指针被改坏（栈上写越界踩了栈帧） |
| 4 | MSTKERR | 异常入栈失败 | 栈顶已越界到非法区（栈溢出，常见于中断里放大数组） |
| 5 | MLSPERR | 浮点惰性保存出错 | FPU 上下文保存时栈不可写（同时会置 HFSR.FORCED） |
| 7 | MMARVALID | MMFAR 内容有效 | 仅当此位为 1，MMFAR 才可信 |

**这一栏最容易被跳过**：MMFSR 置位时，HFSR 往往只显示 FORCED=1，看起来像"没有具体原因"；
实际上是 MPU 先把访问拦下来了。**没开 MPU 却报 MMFSR，先怀疑栈/权限配置被运行期改过**（有的 RTOS 会在任务切换时改 MPU 区域）。

MMFSR 与 UFSR/BFSR 可以同时置位：MPU 拦下访问后引发的连锁故障，**先处理 MMFSR 那一位**（它是首因）。

### 2.2 UFSR（用法故障，多为软件写错）

| 位 | 名称 | 含义 | 常见真因 |
|---|---|---|---|
| 16 | UNDEFINSTR | 未定义指令 | 函数指针野指针、跳到了数据区 |
| 17 | INVSTATE | 非法状态（Thumb 位为 0） | 函数指针最低位为 0，跳到 ARM 态 |
| 18 | INVPC | 非法 PC | 返回地址被破坏 |
| 19 | NOCP | 协处理器不可用 | 用了 FPU 但没使能 |
| 24 | UNALIGNED | 非对齐访问 | 结构体强转、`packed` 指针取址 |
| 25 | DIVBYZERO | 除零 | 未做除数检查（需使能才触发） |

### 2.3 BFSR（总线故障，多为地址/时序问题）

| 位 | 名称 | 含义 | 常见真因 |
|---|---|---|---|
| 8 | IBUSERR | 取指总线错误 | PC 飞到非法区 |
| 9 | PRECISERR | 精确数据总线错误 | 访问了不存在的地址（BFAR 可信） |
| 10 | IMPRECISERR | 不精确总线错误 | 写缓冲延迟报错，真因在前几条指令 |
| 11 | UNSTKERR | 出栈失败 | 栈指针已损坏 |
| 12 | STKERR | 入栈失败 | 栈溢出到非法区 |

**PRECISERR 与 IMPRECISERR 的区别很关键**：前者能靠 BFAR 直接定位；后者要往前找。

### 2.4 MMFAR / BFAR 是否可信

- 读 `CFSR.MMARVALID`（位 7）判断 MMFAR 是否有效。
- 读 `CFSR.BFARVALID`（位 15）判断 BFAR 是否有效。
- 无效时这两个寄存器里的值是上次残留，**不要拿它当结论**。

## 三、判读顺序

```
├─ 读 HFSR.FORCED（位 30）→ 1：真因在 CFSR，继续读 CFSR
├─ 读 CFSR → 非 0：按上表定位是哪一类
├─ MMFSR 非 0 → 先看它是首因：MPU 区域权限 / 栈入出栈失败 / 浮点保存；再回看被拦下的那次访问
├─ UFSR 非 0 → 软件问题：查函数指针、除零、FPU 使能、对齐
├─ BFSR.PRECISERR → 读 BFAR：地址落在哪（Flash 外/RAM 外/外设保留区）
└─ BFSR.IMPRECISERR → 关写缓冲复现，或逐步缩小范围定位
```

## 四、常见组合速查

| CFSR 组合 | 结论 |
|---|---|
| UNDEFINSTR + INVSTATE | 函数指针野了，或跳到了非 Thumb 地址 |
| PRECISERR + BFAR=0x00000000 | 空指针解引用 |
| PRECISERR + BFAR 在 0x2xxxxxxx 之外 | 访问了不存在的外设/内存 |
| STKERR | 栈溢出，查局部大数组与中断嵌套 |
| NOCP | 用了浮点但没开 FPU（`SCB->CPACR`） |
| 全 0 但确实进了 HardFault | 可能是双故障或未使能细分故障，查 SHCSR |
| IACCVIOL / DACCVIOL（+ MMFAR 有效） | MPU 区域权限与访问冲突：查该地址落在哪个 region、RW/RO/X 位怎么配（RTOS 改 MPU 后最常见） |
| MSTKERR / MUNSTKERR | 栈越界或栈指针被踩：查任务栈大小、中断嵌套深度、栈上大数组 |
