# 链接错误、启动文件与段放置

## 一、链接错误速查

| 报错 | 真因 | 修法 |
|---|---|---|
| `L6200E: Symbol xxx multiply defined` | 同一个函数/变量在多个 .c 里定义，或头文件里定义了变量 | 头文件只放声明（`extern`），定义放 .c |
| `L6218E: Undefined symbol xxx` | 有声明没实现；或该 .c 没加进工程；或库没链 | 先确认 .c 在工程里，再查是否漏链库 |
| `L6915E: Library reports error: __use_no_semihosting was requested` | 用了 printf 但没实现 `_sys_exit` 等桩函数 | 加 retarget 桩，或勾选 MicroLIB |
| `L6406E: No space in execution regions` | 区长度不够 / 代码体积超 | 看 map 谁占的；必要时改 .sct 或开优化 |
| `L6407E: Sections of aggregate size ... could not be allocated` | 同上，离散分配失败 | 同上 |
| `Error: L6218E: Undefined symbol SystemInit` | 启动文件与工程不匹配 | 换对应芯片的启动文件 |

## 二、启动文件（startup_xxx.s）

| 要点 | 说明 |
|---|---|
| 中断向量表 | 第一项是初始 MSP，第二项是 Reset_Handler；顺序错就起不来 |
| `__initial_sp` / 栈大小 | 栈太小会在深调用或中断嵌套时踩到 .data |
| `SystemInit` | 在 `Reset_Handler` 里、进 main 之前调用；漏了时钟还是默认内部 RC |
| 弱定义中断服务 | 默认是死循环，用来抓"进了没实现的中断" |
| 与芯片型号匹配 | F1/F4/G4/H5 的向量表不同，用错型号必挂 |

判据：程序一上电就死在 `Default_Handler`，说明触发了未实现的中断。

## 三、段放置

| 段 | 内容 | 放哪 |
|---|---|---|
| `.text` / `+RO` | 代码、常量 | Flash |
| `.data` / `+RW` | 有初值的全局变量 | 运行时在 RAM，初值存 Flash |
| `.bss` / `+ZI` | 未初始化/零初始化全局变量 | RAM |
| 栈 | MSP/PSP | RAM 顶端，向下生长 |
| 堆 | malloc 用 | 与栈之间，大小由 .sct 或启动文件定 |

常见坑：**RAM 用量算漏了栈和堆**。map 里 RAM 用了 90%，实际跑起来栈一压就溢出，
表现为"跑一会儿莫名 HardFault"。

判据：看 map 的 `Total RW Size` 与芯片 RAM 对比，**留 20% 以上给栈**。

## 四、printf 的三条路

| 方案 | 代价 | 适用 |
|---|---|---|
| MicroLIB + 重定向 `fputc` | 代码小，功能少（无浮点） | 资源紧、只打印整数/字符串 |
| 标准库 + 重定向 `_write` | 功能全，代码大 | 有 Flash 余量 |
| 自己写轻量格式化 | 最小，但要自己实现 | 极度受限或实时性要求高 |

浮点打印在 Keil 默认不开启，需要勾选 `Use float from library` 或加 `--u_printf_float` 类选项。
没开时 `printf("%f")` 输出空或乱码，很容易被误判成串口问题。

## 五、排查顺序

1. 先看**第一个**链接错误，后面的多半是它的连锁反应。
2. 打开 map 文件，找 `Total RO Size` / `Total RW Size`，与芯片实际容量对比。
3. 找不到符号 → 在 map 里搜该符号，看它是否被链接进来。
4. 起不来 → 看启动文件是否匹配、向量表是否在最前、VTOR 是否设置正确。
