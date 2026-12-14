# -*- coding: utf-8 -*-
"""项目级静态扫描：NVIC 优先级 / DMA 配置。

与 reviewer.py 的关系：
  - reviewer 逐文件做 C 语法/语义规则；
  - 本模块跨文件看「中断优先级表」「DMA 流/通道占用」，补的是项目级判据。
输出沿用 reviewer 的 issue dict 形状，便于汇总与 HTML 渲染。
"""
from __future__ import annotations

import os
import re

SOURCE_EXTS = (".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hh")

# STM32 4 位优先级的 NVIC_PRIORITYGROUP_x → 抢占位数
GROUP_BITS = {
    "NVIC_PRIORITYGROUP_0": 0,
    "NVIC_PRIORITYGROUP_1": 1,
    "NVIC_PRIORITYGROUP_2": 2,
    "NVIC_PRIORITYGROUP_3": 3,
    "NVIC_PRIORITYGROUP_4": 4,
}


def strip_comments_strings(src):
    """去掉注释与字符串，保留换行与字符位置（与 reviewer 同口径的轻量版）。"""
    out = []
    i, n = 0, len(src)
    state = "code"
    while i < n:
        c = src[i]
        if state == "code":
            if c == "/" and i + 1 < n and src[i + 1] == "/":
                state = "line"
                out.append("  ")
                i += 2
                continue
            if c == "/" and i + 1 < n and src[i + 1] == "*":
                state = "block"
                out.append("  ")
                i += 2
                continue
            if c in ("'", '"'):
                state = "str"
                out.append(c)
                i += 1
                continue
            out.append(c)
            i += 1
        elif state == "line":
            if c == "\n":
                state = "code"
                out.append("\n")
            else:
                out.append(" ")
            i += 1
        elif state == "block":
            if c == "*" and i + 1 < n and src[i + 1] == "/":
                state = "code"
                out.append("  ")
                i += 2
                continue
            out.append("\n" if c == "\n" else " ")
            i += 1
        else:  # str
            if c == "\\" and i + 1 < n:
                out.append("  ")
                i += 2
                continue
            out.append("\n" if c == "\n" else " ")
            if c in ("'", '"'):
                state = "code"
            i += 1
    return "".join(out)


def iter_sources(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", ".git", "build", "Debug", "Release")]
        for fn in sorted(fns):
            if fn.lower().endswith(SOURCE_EXTS):
                yield os.path.join(dp, fn)


_VENDOR_DIRS = ("drivers", "cmsis")
_KNOWN_MW = ("freertos", "lwip", "usb_device", "usb_host", "fatfs", "littlefs",
             "mbedtls", "wolfssl", "touchgfx", "threadx", "filex", "netxduo",
             "usbx", "azure", "cmsis_os")


def _is_vendor_source(path):
    """供应商代码（HAL/CMSIS/第三方 Middlewares）不算工程自有实现。

    CMSIS 头文件里有 SCB_InvalidateDCache 的**函数定义**、HAL 里有
    __weak HAL_DMA_ErrorCallback 定义和 DMAMUX 兼容宏；若把它们算进
    “工程已做 cache 维护/有错误回调/用 DMAMUX”，规则会被永久静默或误报。

    注意：只排除 Middlewares/Third_Party、Middlewares/ST 和已知组件；
    Middlewares/MyLib 这类自定义中间件仍要扫描。
    """
    parts = [p.lower() for p in os.path.normpath(path).split(os.sep)]
    for i, p in enumerate(parts):
        if p in _VENDOR_DIRS or "hal_driver" in p:
            return True
        if p == "middlewares":
            rest = parts[i + 1:]
            if rest and rest[0] in ("third_party", "st"):
                return True
            if any(any(k in r for k in _KNOWN_MW) for r in rest):
                return True
    return False


def _read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def _parse_int(expr, macros):
    """解析整数/宏/简单括号表达式；解析不了返回 None。"""
    if expr is None:
        return None
    s = expr.strip()
    while s.startswith("(") and s.endswith(")"):
        s = s[1:-1].strip()
    m = re.fullmatch(r"(0[xX][0-9a-fA-F]+|\d+)[uUlL]*", s)
    if m:
        return int(m.group(1), 0)
    if s in macros:
        return _parse_int(macros[s], macros)
    return None


def _collect_macros(files):
    macros = {}
    for path in files:
        text = strip_comments_strings(_read(path))
        for m in re.finditer(r"^\s*#\s*define\s+([A-Za-z_]\w*)\s+(.+?)\s*$", text, re.M):
            name, val = m.group(1), m.group(2)
            if name not in macros:
                macros[name] = val
    return macros


def _issue(rule, severity, file, line, title, description, suggestion,
           confidence="verified"):
    return {
        "rule_id": rule,
        "severity": severity,
        "line": line,
        "title": title,
        "description": description,
        "suggestion": suggestion,
        "file": file,
        "confidence": confidence,
    }


def _find_handler_body(text, name):
    """返回函数体（括号配对），找不到返回 None。"""
    m = re.search(r"\b" + re.escape(name) + r"\s*\([^;{}]*\)\s*\{", text)
    if not m:
        return None
    return _body_at(text, m.end() - 1)


def _body_at(text, brace_pos):
    """从 { 位置做括号配对，返回函数体；不配对返回 None。"""
    depth = 0
    for i in range(brace_pos, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[brace_pos:i + 1]
    return None


def _strip_preprocessor(text):
    """去掉预处理指令行但保留换行，使行号不变。

    ST 的 USB 例程会把同一个 handler 写成：
        #ifdef USE_USB_FS
        void OTG_FS_IRQHandler(void)
        #else
        void OTG_HS_IRQHandler(void)
        #endif
        { ... }
    去掉 #ifdef/#else/#endif 后才能把两个名字都认成已实现。
    """
    out = []
    for line in text.splitlines(True):
        if line.lstrip().startswith("#"):
            out.append("\n" if line.endswith("\n") else "")
        else:
            out.append(line)
    return "".join(out)


# handler 定义：允许中间夹着其它 handler 的签名（#ifdef 分支）再出现 {
_HANDLER_DEF_RE = re.compile(
    r"\b([A-Za-z_]\w*_IRQHandler)\s*\([^;{}]*\)\s*"
    r"(?:[A-Za-z_]\w*\s+[A-Za-z_]\w*_IRQHandler\s*\([^;{}]*\)\s*)*"
    r"\{")


_ISR_SAFE_RE = re.compile(
    r"\b(?:[A-Za-z_]\w*FromISR|osMessageQueuePut|osMessagePut|osSemaphoreRelease|"
    r"osEventFlagsSet|osThreadFlagsSet|osSignalSet)\s*\(")

# 只收录跨 F1/F4/H7 名称一致的常见外设，避免猜错 IRQ 名
_INSTANCE_IRQ = {
    "USART1": "USART1_IRQn", "USART2": "USART2_IRQn", "USART3": "USART3_IRQn",
    "UART4": "UART4_IRQn", "UART5": "UART5_IRQn", "USART6": "USART6_IRQn",
    "SPI1": "SPI1_IRQn", "SPI2": "SPI2_IRQn", "SPI3": "SPI3_IRQn",
    "I2C1": "I2C1_EV_IRQn", "I2C2": "I2C2_EV_IRQn", "I2C3": "I2C3_EV_IRQn",
    "ADC1": "ADC1_2_IRQn", "ADC2": "ADC1_2_IRQn", "ADC3": "ADC3_IRQn",
    "TIM2": "TIM2_IRQn", "TIM3": "TIM3_IRQn", "TIM4": "TIM4_IRQn",
    "TIM5": "TIM5_IRQn", "TIM7": "TIM7_IRQn",
    "OTG_FS": "OTG_FS_IRQn", "OTG_HS": "OTG_HS_IRQn",
}

_CALLBACK_RE = re.compile(
    r"\b((?:HAL_[A-Za-z0-9_]*Callback)|(?:[A-Za-z_]\w*_IRQHandler))\s*\([^;{}]*\)\s*\{")


def scan_nvic(root, freertos=False):
    """扫描 NVIC 优先级配置。返回 (issues, unknowns)。"""
    files = list(iter_sources(root))
    macros = _collect_macros(files)
    issues, unknowns = [], []

    groupings = []          # (value, file, line)
    priorities = []         # (irq, pre, sub, file, line)
    priority_calls = 0      # 找到的 NVIC_SetPriority 调用数（含无法静态解析的）
    uses_scheduler = False  # 是否启动 FreeRTOS 调度器（端口会覆盖 SysTick/PendSV 优先级）
    enabled = []            # (irq, file, line)
    handlers = {}           # irq -> (file, body)
    from_isr = set()
    isr_callbacks = []      # (irq, file, line, func, instance) 回调里调用 ISR-safe API

    for path in files:
        raw = _read(path)
        text = strip_comments_strings(raw)
        for m in re.finditer(r"\b(?:HAL_)?NVIC_SetPriorityGrouping\s*\(\s*([^)]+)\)", text):
            val = _parse_int(m.group(1), macros)
            if val is None and m.group(1).strip() in GROUP_BITS:
                val = GROUP_BITS[m.group(1).strip()]
            if val is not None:
                groupings.append((val, path, _line_of(text, m.start())))
        for m in re.finditer(r"\b(?:HAL_)?NVIC_SetPriority\s*\(\s*([A-Za-z_]\w*)\s*,\s*([^,]+),\s*([^)]+)\)", text):
            priority_calls += 1
            irq = m.group(1)
            pre = _parse_int(m.group(2), macros)
            sub = _parse_int(m.group(3), macros)
            if pre is not None:
                priorities.append((irq, pre, sub, path, _line_of(text, m.start())))
        # CMSIS 两参数形式：NVIC_SetPriority(IRQn, prio)（nRF/裸机常用，sub 视为 None）
        for m in re.finditer(r"(?<!HAL_)\bNVIC_SetPriority\s*\(\s*([A-Za-z_]\w*)\s*,\s*([^,)]+)\)", text):
            priority_calls += 1
            irq = m.group(1)
            pre = _parse_int(m.group(2), macros)
            if pre is not None:
                priorities.append((irq, pre, None, path, _line_of(text, m.start())))
        for m in re.finditer(r"\b(?:HAL_)?NVIC_EnableIRQ\s*\(\s*([A-Za-z_]\w*)\s*\)", text):
            enabled.append((m.group(1), path, _line_of(text, m.start())))

        norm = _strip_preprocessor(text)
        if not uses_scheduler and re.search(r"\b(?:osKernelStart|vTaskStartScheduler)\s*\(", norm):
            uses_scheduler = True
        for m in _HANDLER_DEF_RE.finditer(norm):
            span = m.group(0)
            body = _body_at(norm, m.end() - 1)
            if body is None:
                continue
            line = _line_of(norm, m.start())
            # #ifdef 分支里可能一次声明多个 handler 名（OTG_FS / OTG_HS），全部算已实现
            for name in re.findall(r"\b([A-Za-z_]\w*_IRQHandler)\s*\(", span):
                handlers[name] = (path, body, line)
                if _ISR_SAFE_RE.search(body):
                    from_isr.add(name)
        # HAL 回调/IRQHandler 里调用 ISR-safe API，并用 ->Instance 指明外设
        for m in _CALLBACK_RE.finditer(norm):
            func = m.group(1)
            body = _body_at(norm, m.end() - 1)
            if not body or not _ISR_SAFE_RE.search(body):
                continue
            line = _line_of(norm, m.start())
            for im in re.finditer(r"->Instance\s*==\s*([A-Za-z_]\w*)", body):
                inst = im.group(1)
                irq = _INSTANCE_IRQ.get(inst)
                if irq:
                    isr_callbacks.append((irq, path, line, func, inst))

    # 1) 分组不一致
    if len(set(g[0] for g in groupings)) > 1:
        first = groupings[0]
        issues.append(_issue(
            "NVIC-GRP-001", "high", first[1], first[2],
            "同一工程设置了多个 NVIC 优先级分组",
            "检测到分组值：%s。后写入的会覆盖先写入的，中断抢占行为与代码预期不一致。"
            % ", ".join("%s@%s:%d" % (g[0], os.path.basename(g[1]), g[2]) for g in groupings),
            "只保留一处 NVIC_SetPriorityGrouping（通常在 main 初始化最前面），其余删除。"))

    lib_max = None
    for name in ("configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY",
                 "configMAX_SYSCALL_INTERRUPT_PRIORITY"):
        if name in macros:
            lib_max = _parse_int(macros[name], macros)
            if name == "configMAX_SYSCALL_INTERRUPT_PRIORITY" and lib_max is not None:
                prio_bits = _parse_int(macros.get("configPRIO_BITS", "4"), macros) or 4
                # configMAX_SYSCALL 是已移位值；换回 library 口径
                if lib_max > (1 << prio_bits) - 1:
                    lib_max >>= (8 - prio_bits)
            break
    if freertos and lib_max is None:
        unknowns.append({
            "item": "FreeRTOS 中断优先级上限",
            "reason": "未找到 configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY / configMAX_SYSCALL_INTERRUPT_PRIORITY",
            "how_to_verify": "确认 FreeRTOSConfig.h 是否在工程内，或改用 --freertos 并给出配置文件路径",
        })

    by_irq = {}
    for irq, pre, sub, path, line in priorities:
        by_irq.setdefault(irq, []).append((pre, sub, path, line))

    if lib_max is not None:
        # 2) SysTick/PendSV 必须是最高数值（最低优先级）
        for irq in ("SysTick_IRQn", "PendSV_IRQn", "SVCall_IRQn"):
            for pre, sub, path, line in by_irq.get(irq, []):
                if pre < lib_max:
                    # FreeRTOS 端口会在 xPortStartScheduler 里重设 SysTick/PendSV；
                    # 应用层在启动调度器前的赋值会被覆盖，降为 low 并说明，避免误判 high。
                    overridden = (uses_scheduler and irq in ("SysTick_IRQn", "PendSV_IRQn")
                                  and "port" not in os.path.basename(path).lower())
                    sev = "low" if overridden else "high"
                    extra = (" 该赋值在应用层、通常在启动调度器之前；FreeRTOS 端口会重新设置 %s，"
                             "最终优先级以端口层为准。" % irq) if overridden else ""
                    issues.append(_issue(
                        "NVIC-RTOS-001", sev, path, line,
                        "%s 优先级高于 FreeRTOS 系统调用上限" % irq,
                        "该中断抢占优先级=%d，configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY=%d。"
                        "FreeRTOS 要求 SysTick/PendSV/SVC 为最低优先级，否则调度器与临界区会被打断。%s"
                        % (pre, lib_max, extra),
                        "把 %s 设为最低优先级（如 %d），并确认 configKERNEL_INTERRUPT_PRIORITY 一致。"
                        % (irq, (1 << 4) - 1), confidence="inferred" if overridden else "verified"))

        # 3) 调用 FromISR 的中断，优先级不能高于 max syscall
        for name in sorted(from_isr):
            irq = name[:-len("_IRQHandler")] + "_IRQn"
            for pre, sub, path, line in by_irq.get(irq, []):
                if pre < lib_max:
                    issues.append(_issue(
                        "NVIC-RTOS-002", "high", path, line,
                        "%s 调用 FromISR API 但优先级过高" % name,
                        "%s 的抢占优先级=%d，高于 configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY=%d。"
                        "FreeRTOS 会断言或直接破坏内核数据结构。" % (irq, pre, lib_max),
                        "把该中断优先级数值调到 >= %d，或改用不调用 FreeRTOS API 的中断处理。" % lib_max))

        # 3b) HAL 回调（通常由 ISR 调用）里的 FromISR / CMSIS-RTOS2 ISR-safe API
        reported_cb = set(from_isr)
        for irq, path, line, func, inst in isr_callbacks:
            if func in reported_cb:
                continue
            for pre, sub, ppath, pline in by_irq.get(irq, []):
                if pre < lib_max:
                    issues.append(_issue(
                        "NVIC-RTOS-002", "high", path, line,
                        "%s 在 ISR 回调里调用 ISR-safe API，但 %s 优先级过高" % (func, irq),
                        "%s->Instance=%s，回调通常由 %s 中断调用；该中断抢占优先级=%d，"
                        "高于 configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY=%d。"
                        "FreeRTOS/CMSIS-RTOS2 会断言或破坏内核数据结构。"
                        % (func, inst, irq, pre, lib_max),
                        "把 %s 的优先级调到 >= %d，或不要在回调里调用 ISR-only API。" % (irq, lib_max),
                        confidence="inferred"))
                    reported_cb.add(func)
                    break

    # 4) 使能了中断但没有实现 handler（可能通过宏别名实现，或实现不在扫描目录）
    alias_to_handler = {}
    for name, val in macros.items():
        v = str(val).strip().strip('()')
        if re.fullmatch(r"[A-Za-z_]\w*_IRQHandler", v):
            alias_to_handler[name] = v
    implemented = set(handlers)
    for name in list(handlers):
        if name in alias_to_handler:
            implemented.add(alias_to_handler[name])
    # 反向：实现的是别名目标（如 UARTE0_UART0_IRQHandler），
    # 但 NVIC 里使能的是别名名（UART0_IRQn -> UART0_IRQHandler）时，也要算已实现。
    for alias, target in alias_to_handler.items():
        if target in implemented:
            implemented.add(alias)
    for irq, path, line in enabled:
        handler = irq[:-len("_IRQn")] + "_IRQHandler" if irq.endswith("_IRQn") else None
        if handler and handler not in implemented:
            issues.append(_issue(
                "NVIC-HANDLER-001", "low", path, line,
                "扫描范围内未找到 %s 的实现" % handler,
                "启动文件的 weak 默认处理函数通常是死循环；也可能实现通过宏别名放在库/未扫描目录。"
                "本次只看了给定目录，不能断言整个工程都没有。",
                "确认该中断由谁处理：在工程全局搜索 %s 或它的宏别名；若确实没有，补实现。" % handler,
                confidence="inferred"))

    # 5) 优先级重复（提示）：按 (pre, sub) 分组，一组只报一条，列出所有中断
    prio_groups = {}
    prio_order = []
    for irq, pre, sub, path, line in priorities:
        key = (pre, sub)
        if key not in prio_groups:
            prio_groups[key] = []
            prio_order.append(key)
        prio_groups[key].append((irq, path, line))
    for key in prio_order:
        items = prio_groups[key]
        if len(items) <= 1:
            continue
        pre, sub = key
        irq0, path0, line0 = items[0]
        names = ", ".join(x[0] for x in items)
        issues.append(_issue(
            "NVIC-PRIO-001", "info", path0, line0,
            "多个中断使用相同抢占/子优先级 (pre=%s, sub=%s)" % (pre, sub),
            "同一优先级组有 %d 个中断：%s。同抢占级不会嵌套，但可能增加中断延迟。"
            % (len(items), names),
            "确认这些中断不需要互相抢占；需要时再调优先级。",
            confidence="verified"))

    if not priorities:
        if priority_calls:
            reason = ("找到 %d 处 NVIC_SetPriority 调用，但优先级是运行时变量或宏无法静态解析"
                      % priority_calls)
            how = "查看这些调用实际传入的优先级；若要静态检查，把优先级改成编译期常量或宏"
        else:
            reason = "工程内没有找到 NVIC_SetPriority / HAL_NVIC_SetPriority 调用"
            how = "确认中断优先级是否在 CubeMX 生成的 stm32xxxx_hal_msp.c 或 FreeRTOS 端口层设置"
        unknowns.append({
            "item": "中断优先级配置",
            "reason": reason,
            "how_to_verify": how,
        })
    return issues, unknowns


DMA_ALIGN_SAME = {
    "DMA_PDATAALIGN_BYTE": "DMA_MDATAALIGN_BYTE",
    "DMA_PDATAALIGN_HALFWORD": "DMA_MDATAALIGN_HALFWORD",
    "DMA_PDATAALIGN_WORD": "DMA_MDATAALIGN_WORD",
}


def scan_dma(root, chip=None):
    """扫描 DMA 初始化：流/通道冲突、宽度不一致、循环模式回调、Cache、NDTR/错误中断/DMAMUX/外设请求。"""
    files = list(iter_sources(root))
    app_files = [p for p in files if not _is_vendor_source(p)]
    app_text = "\n".join(strip_comments_strings(_read(p)) for p in app_files)
    issues, unknowns = [], []

    handles = {}
    for path in app_files:
        text = strip_comments_strings(_read(path))
        for m in re.finditer(r"\bDMA_HandleTypeDef\s+([A-Za-z_]\w*)\s*;", text):
            h = m.group(1)
            # `extern DMA_HandleTypeDef h;` 只是引用声明，真正定义/初始化在别的文件；
            # 若已有定义，不要用 extern 行的行号覆盖它。
            line_start = text.rfind("\n", 0, m.start()) + 1
            is_extern = bool(re.search(r"\bextern\b", text[line_start:m.start()]))
            if is_extern and h in handles:
                continue
            start = m.end()
            # 搜索声明之后的整个文件：CubeMX 常把 handle 声明放文件头、
            # .Instance/.Init 赋值放到后面的 MX_DMA_Init，3000 字符窗口会漏掉
            # （真实 STM32H7 DMA_FIFOMode 例程就是声明 47 行、初始化 180 行）。
            window = text[start:]
            inst = re.search(r"\b" + re.escape(h) + r"\.Instance\s*=\s*([A-Za-z_]\w*)", window)
            ch = re.search(r"\b" + re.escape(h) + r"\.Init\.Channel\s*=\s*([A-Za-z_]\w*)", window)
            psize = re.search(r"\b" + re.escape(h) + r"\.Init\.PeriphDataAlignment\s*=\s*([A-Za-z_]\w*)", window)
            msize = re.search(r"\b" + re.escape(h) + r"\.Init\.MemDataAlignment\s*=\s*([A-Za-z_]\w*)", window)
            mode = re.search(r"\b" + re.escape(h) + r"\.Init\.Mode\s*=\s*([A-Za-z_]\w*)", window)
            direction = re.search(r"\b" + re.escape(h) + r"\.Init\.Direction\s*=\s*([A-Za-z_]\w*)", window)
            if not inst:
                continue
            handles[h] = {
                "file": path, "line": _line_of(text, m.start()),
                "instance": inst.group(1),
                "channel": ch.group(1) if ch else None,
                "psize": psize.group(1) if psize else None,
                "msize": msize.group(1) if msize else None,
                "mode": mode.group(1) if mode else None,
                "direction": direction.group(1) if direction else None,
            }

    # 1) 同一控制器同一流/通道被多个 handle 使用
    used = {}
    for h, d in handles.items():
        key = (d["instance"], d["channel"])
        if key in used:
            other = used[key]
            issues.append(_issue(
                "DMA-CONFLICT-001", "high", d["file"], d["line"],
                "DMA 流/通道被重复占用：%s %s" % (d["instance"], d["channel"] or ""),
                "%s 与 %s 都使用 %s %s。后初始化的一方会覆盖前者，表现为丢数据或外设不工作。"
                % (h, other, d["instance"], d["channel"] or ""),
                "按参考手册的 DMA 请求映射表换一个流/通道，或合并两个外设的传输。"))
        else:
            used[key] = h

    # 2) 外设/内存宽度不一致
    for h, d in handles.items():
        if d["psize"] and d["msize"] and d["psize"] in DMA_ALIGN_SAME:
            expect = DMA_ALIGN_SAME[d["psize"]]
            if d["msize"] != expect:
                issues.append(_issue(
                    "DMA-ALIGN-001", "high", d["file"], d["line"],
                    "DMA 外设/内存数据宽度不一致",
                    "%s 的 PeriphDataAlignment=%s，MemDataAlignment=%s。"
                    "宽度不匹配会导致半字当字节、数据错位。" % (h, d["psize"], d["msize"]),
                    "把 PSIZE/MSIZE 设为与外设寄存器宽度一致（通常都是 HALFWORD 或 WORD）。"))

    # 3) 循环模式但没有任何半满/全满回调
    has_callback = bool(re.search(r"\b\w*(?:Half)?CpltCallback\b|\bHAL_DMA_RegisterCallback\b",
                                  app_text))
    for h, d in handles.items():
        if d["mode"] == "DMA_CIRCULAR" and not has_callback:
            issues.append(_issue(
                "DMA-CIRC-001", "low", d["file"], d["line"],
                "DMA 循环模式但扫描范围内未见半满/全满回调",
                "%s 配置为 DMA_CIRCULAR，但工程内没有 *CpltCallback / *HalfCpltCallback。"
                "若主程序轮询 NDTR/缓冲读取，这是正常用法；若依赖中断搬运，缓冲区会被覆盖。" % h,
                "确认数据读取方式：轮询可忽略；中断驱动则注册半满/全满回调做双缓冲。",
                confidence="inferred"))

    # 4) D-Cache + DMA 未见维护（只看工程自有代码：CMSIS 头里有函数定义）
    cache_on = bool(re.search(
        r"\bSCB_EnableDCache\s*\(|\bSCB_CCR_DC\b|SCB->CCR\s*\|=.*SCB_CCR_DC",
        app_text))
    cache_maint = bool(re.search(
        r"\bSCB_(?:Clean|Invalidate|CleanInvalidate)DCache(?:_by_Addr)?\s*\(",
        app_text))
    if cache_on and handles and not cache_maint:
        first = next(iter(handles.values()))
        issues.append(_issue(
            "DMA-CACHE-001", "medium", first["file"], first["line"],
            "工程启用了 D-Cache，但未见 DMA 缓冲的 Cache 维护",
            "检测到 D-Cache 使能，但没有 SCB_CleanDCache / SCB_InvalidateDCache 调用。"
            "若缓冲不在非 Cache 区，CPU 可能读到旧数据或 DMA 读到未回写数据。",
            "收方向 Invalidate、发方向 Clean；或把缓冲放到 MPU 非 Cache 区并 32 字节对齐。",
            confidence="requires_test"))
        unknowns.append({
            "item": "DMA 缓冲区是否位于非 Cache 区",
            "reason": "未找到 MPU 配置或 cache 维护调用，静态无法确认缓冲属性",
            "how_to_verify": "查链接脚本/MPU 配置，或上板读 SCB->CCR.DC 并对比 DMA 前后数据",
        })


    # 5) NDTR/传输长度明显为 0（只抓字面量 0，避免误报变量长度）
    for path in app_files:
        text = strip_comments_strings(_read(path))
        for m in re.finditer(
            r"\bHAL_DMA_Start(?:_IT|_DMA)?\s*\((?:[^;()]|\([^;()]*\))*?,\s*0\s*\)",
            text):
            issues.append(_issue(
                "DMA-NDTR-001", "medium", path, _line_of(text, m.start()),
                "DMA 传输长度被写成 0",
                "HAL_DMA_Start* 的长度参数是常量 0。NDTR=0 时传输不会启动或立即结束，表现为外设无数据。",
                "按数据宽度填写元素个数（不是字节数时不要直接填 sizeof），并确认不为 0。",
                confidence="verified"))
        for m in re.finditer(r"\b(?:__HAL_DMA_SET_COUNTER|LL_DMA_SetDataLength)\s*\(\s*[^,]+,\s*0\s*\)", text):
            issues.append(_issue(
                "DMA-NDTR-001", "medium", path, _line_of(text, m.start()),
                "DMA 计数器/长度被写成 0",
                "看到把 DMA 长度/NDTR 设为常量 0。",
                "按数据宽度填写非 0 的传输计数。",
                confidence="verified"))

    # 6) 只开了 TC、完全没有 TE/DME/错误回调（保守：必须同时看到显式 TC 使能/完成回调，且全局无错误处理）
    has_tc = bool(re.search(
        r"\bDMA_IT_TC\b|\bXferCpltCallback\s*=|\bHAL_DMA_RegisterCallback\s*\([^,]+,\s*HAL_DMA_XFER_CPLT_CB_ID",
        app_text))
    has_err = bool(re.search(
        r"\bDMA_IT_TE\b|\bDMA_IT_DME\b|\bTEIE\b|\bXferErrorCallback\b|\bHAL_DMA_ErrorCallback\s*\(|"
        r"HAL_DMA_RegisterCallback\s*\([^,]+,\s*HAL_DMA_XFER_ERROR_CB_ID",
        app_text))
    if has_tc and not has_err:
        first = next(iter(handles.values()), None)
        if first:
            issues.append(_issue(
                "DMA-ERR-001", "medium", first["file"], first["line"],
                "只处理 DMA 传输完成，未见传输错误(TE/DME)处理",
                "扫描范围内有 DMA_IT_TC / 完成回调，但没有 DMA_IT_TE、DME、XferErrorCallback 或 HAL_DMA_ErrorCallback。"
                "出错时可能卡在 TC 等待或静默丢数据。",
                "使能 TE/DME 中断并实现错误回调（或确认 HAL_DMA_IRQHandler 路径会处理 TE 并转到 ErrorCallback）。",
                confidence="inferred"))

    # 7) DMAMUX：无映射表不猜请求号；仅当工程自有代码已出现 Request 赋值/DMAMUX API，却有 handle 完全没写 Request 时提示
    uses_mux = bool(re.search(
        r"\.Init\.Request\s*=|\bHAL_DMAEx_ConfigMuxRequest\b|\bDMAMUX1_Channel\d+\b",
        app_text))
    # H5 链表 DMA（HAL_DMAEx_List_*）把请求写在 NodeConfig.Init.Request，
    # handle 本身没有 .Init.Request；此时不能用“handle 缺 Request”判错。
    uses_ll_list = bool(re.search(r"\bHAL_DMAEx_List_(?:Init|BuildNode|InsertNode|LinkQ|Start)", app_text))
    ll_has_request = bool(re.search(r"\.Init\.Request\s*=\s*(?:GPDMA1_REQUEST_|DMA_REQUEST_)", app_text))
    if uses_mux:
        for h, d in handles.items():
            path = d["file"]
            text = strip_comments_strings(_read(path))
            window_has_req = re.search(
                r"\b" + re.escape(h) + r"\.Init\.Request\s*=", text)
            if window_has_req:
                continue
            if uses_ll_list and ll_has_request:
                continue
            issues.append(_issue(
                "DMA-MUX-001", "medium", path, d["line"],
                "DMAMUX 工程中 %s 未配置 Init.Request" % h,
                "工程其它地方使用了 DMAMUX/Init.Request，但该 handle 没有 Request 字段。请求号与通道不匹配或未连接时传输不会启动。",
                "按参考手册的 DMAMUX 请求映射填写 Init.Request；本工具没有完整请求号对照表，不核对该号是否与外设一致。",
                confidence="inferred"))
    # 没有 DMAMUX 痕迹时禁用本规则（F4 等用 Channel 的器件不要猜）

    # 8) 外设 DMA 请求位：仅当用户直接 HAL_DMA_Start* 且未见 HAL_*_DMA / DMxR 使能
    uses_direct_start = bool(re.search(r"\bHAL_DMA_Start(?:_IT|_DMA)?\s*\(", app_text))
    uses_hal_pref_dma = bool(re.search(
        r"\bHAL_(?:UART|USART|SPI|I2C|ADC|DAC)_[A-Za-z]*DMA\b|"
        r"\bUSART_CR3_DMA[RT]\b|\bSPI_CR2_(?:RX|TX)DMAEN\b|"
        r"\b__HAL_(?:UART|USART|SPI|I2C)_DMA_ENABLE\b|"
        r"\bLL_(?:USART|SPI|I2C)_EnableDMAReq",
        app_text))
    if uses_direct_start and not uses_hal_pref_dma:
        # 内存到内存（DMA_MEMORY_TO_MEMORY）由软件触发，不需要外设 DMA 请求位，
        # 只在存在非 M2M handle 时才提示缺请求使能。
        non_m2m = [d for d in handles.values()
                   if d["direction"] != "DMA_MEMORY_TO_MEMORY"]
        first = non_m2m[0] if non_m2m else None
        if first:
            issues.append(_issue(
                "DMA-REQ-001", "medium", first["file"], first["line"],
                "直接启动了 DMA，但未见外设侧 DMA 请求使能",
                "工程调用了 HAL_DMA_Start*，但扫描范围内没有 HAL_*_Transmit_DMA/Receive_DMA/Start_DMA，也没有 USART CR3.DMAR/DMAT、SPI RXDMAEN 等请求位。"
                "流能配好但外设不发请求时，表现为 NDTR 不变、一直等 TC。",
                "改用 HAL_UART_Receive_DMA 等外设 API，或在启动 DMA 前手动置位对应 DMxR。",
                confidence="inferred"))

    if not handles:
        unknowns.append({
            "item": "DMA 初始化",
            "reason": "工程内没有找到 DMA_HandleTypeDef 初始化",
            "how_to_verify": "确认 DMA 是否由 CubeMX 生成在 stm32xxxx_hal_msp.c，或改用寄存器直接配置",
        })
    return issues, unknowns


def scan_project(root, nvic=False, dma=False, freertos=False, chip=None):
    issues, unknowns = [], []
    if nvic:
        i, u = scan_nvic(root, freertos=freertos)
        issues.extend(i)
        unknowns.extend(u)
    if dma:
        i, u = scan_dma(root, chip=chip)
        issues.extend(i)
        unknowns.extend(u)
    return issues, unknowns
