# -*- coding: utf-8 -*-
"""NVIC / DMA 项目级扫描回归。

fixture 在 tmp_path 里动态生成（不放进发布包，避免层级检查报错）。
构造的工程已知有 6 处问题：
  - SysTick 优先级 0（低于 FreeRTOS max syscall 5）
  - USART1 调用 FromISR 但优先级 3
  - I2C1_EV 使能但没实现 handler
  - DMA2_Stream2 / CH4 被 rx/tx 两个 handle 占用
  - rx 的 PSIZE=BYTE 与 MSIZE=WORD 不一致
  - rx 循环模式但没有半满/全满回调
期望：6 条全中，且没有多余 high/medium。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import project_scan  # noqa: E402

MAIN_C = """#include "stm32f4xx_hal.h"
DMA_HandleTypeDef hdma_usart1_rx;
DMA_HandleTypeDef hdma_usart1_tx;
void *q;

void MX_DMA_Init(void)
{
  hdma_usart1_rx.Instance = DMA2_Stream2;
  hdma_usart1_rx.Init.Channel = DMA_CHANNEL_4;
  hdma_usart1_rx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;
  hdma_usart1_rx.Init.MemDataAlignment = DMA_MDATAALIGN_WORD;
  hdma_usart1_rx.Init.Mode = DMA_CIRCULAR;

  hdma_usart1_tx.Instance = DMA2_Stream2;
  hdma_usart1_tx.Init.Channel = DMA_CHANNEL_4;
  hdma_usart1_tx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;
  hdma_usart1_tx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;
}

void NVIC_Config(void)
{
  NVIC_SetPriorityGrouping(NVIC_PRIORITYGROUP_4);
  HAL_NVIC_SetPriority(SysTick_IRQn, 0, 0);
  HAL_NVIC_SetPriority(USART1_IRQn, 3, 0);
  HAL_NVIC_EnableIRQ(USART1_IRQn);
  HAL_NVIC_EnableIRQ(I2C1_EV_IRQn);
}

void USART1_IRQHandler(void)
{
  int hpw = 0;
  int d = 0;
  xQueueSendFromISR(q, &d, &hpw);
}
"""

FREERTOS_H = """#define configPRIO_BITS 4
#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5
#define configMAX_SYSCALL_INTERRUPT_PRIORITY (5 << (8 - configPRIO_BITS))
"""


def make_fixture(tmp_path):
    (tmp_path / "main.c").write_text(MAIN_C, encoding="utf-8")
    (tmp_path / "FreeRTOSConfig.h").write_text(FREERTOS_H, encoding="utf-8")
    return str(tmp_path)


def test_nvic_findings(tmp_path):
    fix = make_fixture(tmp_path)
    issues, unknowns = project_scan.scan_nvic(fix, freertos=True)
    rules = [i["rule_id"] for i in issues]
    assert "NVIC-RTOS-001" in rules, "SysTick 优先级过高应被拦"
    assert "NVIC-RTOS-002" in rules, "FromISR + 高优先级应被拦"
    assert "NVIC-HANDLER-001" in rules, "使能但没实现 handler 应提示"
    assert not unknowns, "FreeRTOSConfig.h 在 fixture 里，不应有 unknown"


def test_dma_findings(tmp_path):
    fix = make_fixture(tmp_path)
    issues, unknowns = project_scan.scan_dma(fix)
    rules = [i["rule_id"] for i in issues]
    assert "DMA-CONFLICT-001" in rules
    assert "DMA-ALIGN-001" in rules
    assert "DMA-CIRC-001" in rules
    # 冲突只报一次，不能两个 handle 各报一次
    assert rules.count("DMA-CONFLICT-001") == 1
    assert not unknowns


def test_no_false_positive_on_empty_dir(tmp_path):
    issues, unknowns = project_scan.scan_project(str(tmp_path), nvic=True, dma=True)
    assert not issues
    assert len(unknowns) == 2, "没有源码时应明确说无法判定，而不是报错"


def test_clean_project_has_no_high_medium(tmp_path):
    """一份配置正确的工程：分组一致、SysTick 最低、DMA 不冲突、宽度一致。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_rx;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_rx.Instance = DMA2_Stream2;\n"
        "  hdma_rx.Init.Channel = DMA_CHANNEL_4;\n"
        "  hdma_rx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;\n"
        "  hdma_rx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;\n"
        "  hdma_rx.Init.Mode = DMA_NORMAL;\n"
        "}\n"
        "void NVIC_Config(void) {\n"
        "  NVIC_SetPriorityGrouping(NVIC_PRIORITYGROUP_4);\n"
        "  HAL_NVIC_SetPriority(SysTick_IRQn, 15, 0);\n"
        "  HAL_NVIC_SetPriority(USART1_IRQn, 6, 0);\n"
        "}\n", encoding="utf-8")
    issues, unknowns = project_scan.scan_project(str(tmp_path), nvic=True, dma=True, freertos=True)
    fatal = [i for i in issues if i["severity"] in ("high", "medium")]
    assert not fatal, [(i["rule_id"], i["description"]) for i in fatal]


def test_macro_priority_value_is_parsed(tmp_path):
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define MY_PRIO 3\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void NVIC_Config(void) {\n"
        "  HAL_NVIC_SetPriority(USART1_IRQn, MY_PRIO, 0);\n"
        "}\n"
        "void USART1_IRQHandler(void) { xQueueSendFromISR(q, 0, 0); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert any(i["rule_id"] == "NVIC-RTOS-002" for i in issues), "宏定义优先级也要能解析"


def test_circular_with_hal_callback_not_reported(tmp_path):
    """ADC/DAC 循环 DMA 常用 HAL_ADC_ConvCpltCallback，不能误报成“没有回调”。"""
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_adc;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_adc.Instance = DMA1_Channel1;\n"
        "  hdma_adc.Init.Mode = DMA_CIRCULAR;\n"
        "}\n"
        "void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *h) { (void)h; }\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert not any(i["rule_id"] == "DMA-CIRC-001" for i in issues)


def test_dma_conflict_only_fixture(tmp_path):
    """独立的冲突正例：两个 handle 占用同一 Stream/Channel，必须命中一次。"""
    (tmp_path / "dma.c").write_text(
        "DMA_HandleTypeDef hdma_adc;\n"
        "DMA_HandleTypeDef hdma_dac;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_adc.Instance = DMA2_Stream0;\n"
        "  hdma_adc.Init.Channel = DMA_CHANNEL_0;\n"
        "  hdma_adc.Init.PeriphDataAlignment = DMA_PDATAALIGN_HALFWORD;\n"
        "  hdma_adc.Init.MemDataAlignment = DMA_MDATAALIGN_HALFWORD;\n"
        "  hdma_dac.Instance = DMA2_Stream0;\n"
        "  hdma_dac.Init.Channel = DMA_CHANNEL_0;\n"
        "  hdma_dac.Init.PeriphDataAlignment = DMA_PDATAALIGN_HALFWORD;\n"
        "  hdma_dac.Init.MemDataAlignment = DMA_MDATAALIGN_HALFWORD;\n"
        "}\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    rules = [i["rule_id"] for i in issues]
    assert rules.count("DMA-CONFLICT-001") == 1


def test_dma_ndtr_zero_hits(tmp_path):
    (tmp_path / "dma.c").write_text(
        "DMA_HandleTypeDef hdma_rx;\n"
        "void start(void) {\n"
        "  hdma_rx.Instance = DMA2_Stream2;\n"
        "  HAL_DMA_Start(&hdma_rx, 0x40011004, buf, 0);\n"
        "}\n"
        "uint8_t buf[16];\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert any(i["rule_id"] == "DMA-NDTR-001" for i in issues)


def test_dma_err_tc_only_hits(tmp_path):
    (tmp_path / "dma.c").write_text(
        "DMA_HandleTypeDef hdma_rx;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_rx.Instance = DMA2_Stream2;\n"
        "  hdma_rx.Init.Channel = DMA_CHANNEL_4;\n"
        "  hdma_rx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;\n"
        "  hdma_rx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;\n"
        "  __HAL_DMA_ENABLE_IT(&hdma_rx, DMA_IT_TC);\n"
        "  hdma_rx.XferCpltCallback = on_cplt;\n"
        "}\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert any(i["rule_id"] == "DMA-ERR-001" for i in issues)


def test_dma_mux_missing_request_hits(tmp_path):
    (tmp_path / "dma.c").write_text(
        "DMA_HandleTypeDef hdma_ok;\n"
        "DMA_HandleTypeDef hdma_bad;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_ok.Instance = DMA1_Channel1;\n"
        "  hdma_ok.Init.Request = DMA_REQUEST_ADC1;\n"
        "  hdma_bad.Instance = DMA1_Channel2;\n"
        "}\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert any(i["rule_id"] == "DMA-MUX-001" and "hdma_bad" in (i.get("title") + i.get("description", "")) for i in issues)


def test_dma_req_direct_start_without_periph_enable(tmp_path):
    (tmp_path / "dma.c").write_text(
        "DMA_HandleTypeDef hdma_rx;\n"
        "void start(void) {\n"
        "  hdma_rx.Instance = DMA2_Stream2;\n"
        "  hdma_rx.Init.Channel = DMA_CHANNEL_4;\n"
        "  hdma_rx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;\n"
        "  hdma_rx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;\n"
        "  HAL_DMA_Start_IT(&hdma_rx, 0x40011004, buf, 16);\n"
        "}\n"
        "uint8_t buf[16];\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert any(i["rule_id"] == "DMA-REQ-001" for i in issues)


def test_new_dma_rules_do_not_flag_clean_hal_uart(tmp_path):
    """HAL_UART_Receive_DMA + 错误回调的干净工程：不应新增 NDTR/ERR/MUX/REQ 的 high/medium。"""
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_usart1_rx;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_usart1_rx.Instance = DMA2_Stream2;\n"
        "  hdma_usart1_rx.Init.Channel = DMA_CHANNEL_4;\n"
        "  hdma_usart1_rx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;\n"
        "  hdma_usart1_rx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;\n"
        "}\n"
        "void app(void) { HAL_UART_Receive_DMA(&huart1, buf, 16); }\n"
        "void HAL_UART_ErrorCallback(UART_HandleTypeDef *h) { (void)h; }\n"
        "void HAL_DMA_ErrorCallback(DMA_HandleTypeDef *h) { (void)h; }\n"
        "uint8_t buf[16];\n",
        encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    bad = [i["rule_id"] for i in issues if i["severity"] in ("high", "medium")
           and i["rule_id"] in ("DMA-NDTR-001", "DMA-ERR-001", "DMA-MUX-001", "DMA-REQ-001")]
    assert not bad, bad


def test_nvic_pendsv_systick_not_lowest(tmp_path):
    """更完整的 FreeRTOS NVIC 正例：PendSV 与 SysTick 都不是最低优先级。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n",
        encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void NVIC_Config(void) {\n"
        "  NVIC_SetPriorityGrouping(NVIC_PRIORITYGROUP_4);\n"
        "  HAL_NVIC_SetPriority(SysTick_IRQn, 1, 0);\n"
        "  HAL_NVIC_SetPriority(PendSV_IRQn, 0, 0);\n"
        "  HAL_NVIC_SetPriority(USART2_IRQn, 4, 0);\n"
        "}\n"
        "void USART2_IRQHandler(void) { xQueueGiveFromISR(q, 0); }\n",
        encoding="utf-8")
    issues, unknowns = project_scan.scan_nvic(str(tmp_path), freertos=True)
    rules = [i["rule_id"] for i in issues]
    assert rules.count("NVIC-RTOS-001") >= 2, rules
    assert "NVIC-RTOS-002" in rules
    assert not unknowns



def test_handle_far_from_instance_is_detected(tmp_path):
    """真实 CubeMX 风格：handle 声明在文件头，.Instance 赋值在 3000 字符之后。

    旧实现只在声明后 3000 字符窗口找 Instance，会漏掉真实工程里的 handle；
    这里用大段填充模拟真实 STM32H7 DMA_FIFOMode 例程（声明 47 行、初始化 180 行）。
    """
    filler = "\n".join("/* padding line %d */" % i for i in range(120))
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_adc;\n"
        "DMA_HandleTypeDef hdma_dac;\n"
        + filler + "\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_adc.Instance = DMA2_Stream0;\n"
        "  hdma_adc.Init.Channel = DMA_CHANNEL_0;\n"
        "  hdma_dac.Instance = DMA2_Stream0;\n"
        "  hdma_dac.Init.Channel = DMA_CHANNEL_0;\n"
        "}\n", encoding="utf-8")
    issues, unknowns = project_scan.scan_dma(str(tmp_path))
    rules = [i["rule_id"] for i in issues]
    assert "DMA-CONFLICT-001" in rules, "远离声明的 Instance 也必须被识别"
    assert not unknowns, "识别到 handle 后不应再报“没找到 DMA 初始化”"


def test_cmsis_definition_is_not_cache_maintenance(tmp_path):
    """CMSIS 头里的 SCB_InvalidateDCache 函数定义不能当作工程已做维护。"""
    (tmp_path / "Drivers" / "CMSIS" / "Include").mkdir(parents=True)
    (tmp_path / "Drivers" / "CMSIS" / "Include" / "core_cm7.h").write_text(
        "__STATIC_INLINE void SCB_InvalidateDCache (void) { }\n"
        "__STATIC_INLINE void SCB_CleanDCache (void) { }\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_adc;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_adc.Instance = DMA2_Stream0;\n"
        "  hdma_adc.Init.Channel = DMA_CHANNEL_0;\n"
        "}\n"
        "void SystemInit(void) { SCB_EnableDCache(); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert any(i["rule_id"] == "DMA-CACHE-001" for i in issues), \
        "只有 CMSIS 定义、工程自身没有维护调用时，必须报 DMA-CACHE-001"


def test_hal_dmamux_macro_does_not_trigger_mux_rule(tmp_path):
    """HAL 兼容头里的 DMAMUX 宏不算工程使用 DMAMUX（F7 用 Channel，不应误报）。"""
    (tmp_path / "Drivers" / "STM32F7xx_HAL_Driver" / "Inc" / "Legacy").mkdir(parents=True)
    (tmp_path / "Drivers" / "STM32F7xx_HAL_Driver" / "Inc" / "Legacy" / "stm32_hal_legacy.h").write_text(
        "#define HAL_DMAMUX1_REQUEST_GEN_EXTI0  HAL_DMAMUX1_REQ_GEN_EXTI0\n"
        "#define DMA_REQUEST_ADC1  DMAMUX1_REQ_ADC1\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_adc;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_adc.Instance = DMA2_Stream0;\n"
        "  hdma_adc.Init.Channel = DMA_CHANNEL_0;\n"
        "  hdma_adc.Init.PeriphDataAlignment = DMA_PDATAALIGN_HALFWORD;\n"
        "  hdma_adc.Init.MemDataAlignment = DMA_MDATAALIGN_HALFWORD;\n"
        "}\n", encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert not any(i["rule_id"] == "DMA-MUX-001" for i in issues), \
        "只有 HAL 兼容宏、没有真实 Init.Request 时不能报 DMAMUX"


def test_memory_to_memory_direct_start_no_req_warning(tmp_path):
    """内存到内存 DMA 由软件触发，不需要外设 DMA 请求位。"""
    (tmp_path / "dma.c").write_text(
        "DMA_HandleTypeDef hdma_mem;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_mem.Instance = DMA2_Stream0;\n"
        "  hdma_mem.Init.Direction = DMA_MEMORY_TO_MEMORY;\n"
        "  hdma_mem.Init.PeriphDataAlignment = DMA_PDATAALIGN_WORD;\n"
        "  hdma_mem.Init.MemDataAlignment = DMA_MDATAALIGN_WORD;\n"
        "  HAL_DMA_Start_IT(&hdma_mem, (uint32_t)&src, (uint32_t)&dst, 16);\n"
        "}\n"
        "uint32_t src[16], dst[16];\n", encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert not any(i["rule_id"] == "DMA-REQ-001" for i in issues), \
        "DMA_MEMORY_TO_MEMORY 不应触发缺外设请求的告警"


def test_h5_linked_list_dma_request_not_flagged(tmp_path):
    """H5 链表 DMA 的请求在 NodeConfig.Init.Request，handle 没有 .Init.Request。"""
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef handle_GPDMA1_Channel0;\n"
        "DMA_NodeConfTypeDef NodeConfig;\n"
        "void MX_DMA_Init(void) {\n"
        "  NodeConfig.Init.Request = GPDMA1_REQUEST_ADC1;\n"
        "  HAL_DMAEx_List_BuildNode(&NodeConfig, &Node);\n"
        "  handle_GPDMA1_Channel0.Instance = GPDMA1_Channel0;\n"
        "  HAL_DMAEx_List_Init(&handle_GPDMA1_Channel0);\n"
        "}\n", encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert not any(i["rule_id"] == "DMA-MUX-001" for i in issues), \
        "链表 DMA 的 NodeConfig.Init.Request 应被认可，不能报 handle 缺 Request"


def test_extern_declaration_does_not_override_definition_line(tmp_path):
    """extern 引用声明不能覆盖真正的 handle 定义位置。"""
    (tmp_path / "main.c").write_text(
        "DMA_HandleTypeDef hdma_adc;\n"
        "DMA_HandleTypeDef hdma_dac;\n"
        "void MX_DMA_Init(void) {\n"
        "  hdma_adc.Instance = DMA2_Stream0;\n"
        "  hdma_adc.Init.Channel = DMA_CHANNEL_0;\n"
        "  hdma_dac.Instance = DMA2_Stream0;\n"
        "  hdma_dac.Init.Channel = DMA_CHANNEL_0;\n"
        "}\n", encoding="utf-8")
    (tmp_path / "msp.c").write_text(
        "extern DMA_HandleTypeDef hdma_adc;\n"
        "void HAL_DMA_MspInit(DMA_HandleTypeDef *h) { (void)h; }\n", encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    conflict = [i for i in issues if i["rule_id"] == "DMA-CONFLICT-001"]
    assert conflict, "两个 handle 同流同通道应报冲突"
    assert conflict[0]["file"].endswith("main.c"), \
        "冲突位置应在定义/初始化文件 main.c，而不是 msp.c 的 extern 声明"


def test_handler_split_by_ifdef_recognized(tmp_path):
    """ST USB 例程用 #ifdef/#else 把 OTG_FS/HS 两个 handler 名写在同一个函数上。"""
    (tmp_path / "main.c").write_text(
        "#ifdef USE_USB_FS\n"
        "void OTG_FS_IRQHandler(void)\n"
        "#else\n"
        "void OTG_HS_IRQHandler(void)\n"
        "#endif\n"
        "{\n"
        "  HAL_HCD_IRQHandler(&hhcd);\n"
        "}\n"
        "void cfg(void) {\n"
        "  HAL_NVIC_EnableIRQ(OTG_FS_IRQn);\n"
        "  HAL_NVIC_EnableIRQ(OTG_HS_IRQn);\n"
        "}\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=False)
    assert not any(i["rule_id"] == "NVIC-HANDLER-001" for i in issues)


def test_handler_macro_alias_reverse_recognized(tmp_path):
    """NVIC 使能别名名（UART0_IRQn），实现的是别名目标（UARTE0_UART0_IRQHandler）。"""
    (tmp_path / "main.c").write_text(
        "#define UART0_IRQHandler UARTE0_UART0_IRQHandler\n"
        "void UARTE0_UART0_IRQHandler(void) { }\n"
        "void cfg(void) { HAL_NVIC_EnableIRQ(UART0_IRQn); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=False)
    assert not any(i["rule_id"] == "NVIC-HANDLER-001" for i in issues)


def test_priority_integer_suffix_parsed(tmp_path):
    """ST 代码常见的 5U/0U 后缀必须能解析，不能当成无法判定。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void cfg(void) { HAL_NVIC_SetPriority(USART1_IRQn, 5U, 0U); }\n", encoding="utf-8")
    issues, unknowns = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert not unknowns, "5U/0U 应被解析，不应报“无法判定优先级”"


def test_systick_before_scheduler_downgraded(tmp_path):
    """调度器启动前的 SysTick 赋值会被 FreeRTOS 端口覆盖，不应报 high。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void main_app(void) {\n"
        "  HAL_NVIC_SetPriority(SysTick_IRQn, 0, 0);\n"
        "  osKernelStart();\n"
        "}\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    rtos = [i for i in issues if i["rule_id"] == "NVIC-RTOS-001"]
    assert rtos and all(i["severity"] == "low" for i in rtos), \
        "调度器启动前的 SysTick 赋值应降为 low"


def test_two_arg_nvic_setpriority_parsed(tmp_path):
    """CMSIS 两参数 NVIC_SetPriority(IRQn, prio) 也要能触发 RTOS-002。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void USART1_IRQHandler(void) { xQueueSendFromISR(q, 0, 0); }\n"
        "void cfg(void) { NVIC_SetPriority(USART1_IRQn, 3); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert any(i["rule_id"] == "NVIC-RTOS-002" for i in issues), \
        "NVIC_SetPriority(IRQn, 3) + FromISR 应命中 RTOS-002"


def test_rtos002_hal_callback_from_isr(tmp_path):
    """FromISR 写在 HAL 回调里，也要按 ->Instance 找到外设 IRQ。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {\n"
        "  if (huart->Instance == USART1) { xQueueSendFromISR(q, &d, 0); }\n"
        "}\n"
        "void cfg(void) { HAL_NVIC_SetPriority(USART1_IRQn, 3, 0); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert any(i["rule_id"] == "NVIC-RTOS-002" for i in issues), \
        "HAL 回调里的 FromISR + USART1 低优先级应命中"


def test_rtos002_cmsis_messagequeue_in_callback(tmp_path):
    """CMSIS-RTOS2 osMessageQueuePut 在 HAL 回调里也要覆盖。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void HAL_TIM_PeriodElapsedCallback(TIM_HandleTypeDef *htim) {\n"
        "  if (htim->Instance == TIM4) { osMessageQueuePut(q, &m, 0, 0); }\n"
        "}\n"
        "void cfg(void) { HAL_NVIC_SetPriority(TIM4_IRQn, 2, 0); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert any(i["rule_id"] == "NVIC-RTOS-002" for i in issues)


def test_rtos002_callback_safe_priority_not_reported(tmp_path):
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {\n"
        "  if (huart->Instance == USART1) { xQueueSendFromISR(q, &d, 0); }\n"
        "}\n"
        "void cfg(void) { HAL_NVIC_SetPriority(USART1_IRQn, 5, 0); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert not any(i["rule_id"] == "NVIC-RTOS-002" for i in issues)


def test_rtos002_callback_without_instance_not_reported(tmp_path):
    """无法确定外设时不要猜 IRQ。"""
    (tmp_path / "FreeRTOSConfig.h").write_text(
        "#define configPRIO_BITS 4\n"
        "#define configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY 5\n", encoding="utf-8")
    (tmp_path / "main.c").write_text(
        "void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {\n"
        "  xQueueSendFromISR(q, &d, 0);\n"
        "}\n"
        "void cfg(void) { HAL_NVIC_SetPriority(USART1_IRQn, 3, 0); }\n", encoding="utf-8")
    issues, _ = project_scan.scan_nvic(str(tmp_path), freertos=True)
    assert not any(i["rule_id"] == "NVIC-RTOS-002" for i in issues)


def test_custom_middleware_is_scanned(tmp_path):
    """Middlewares/MyLib 是自定义代码，不能当供应商目录跳过。"""
    d = tmp_path / "Middlewares" / "MyLib"
    d.mkdir(parents=True)
    (d / "dma.c").write_text(
        "DMA_HandleTypeDef a;\nDMA_HandleTypeDef b;\n"
        "void f(void) {\n"
        "  a.Instance = DMA2_Stream0;\n  a.Init.Channel = DMA_CHANNEL_0;\n"
        "  b.Instance = DMA2_Stream0;\n  b.Init.Channel = DMA_CHANNEL_0;\n"
        "}\n", encoding="utf-8")
    issues, _ = project_scan.scan_dma(str(tmp_path))
    assert any(i["rule_id"] == "DMA-CONFLICT-001" for i in issues)


def test_third_party_middleware_still_ignored(tmp_path):
    d = tmp_path / "Middlewares" / "Third_Party" / "vendor"
    d.mkdir(parents=True)
    (d / "dma.c").write_text(
        "DMA_HandleTypeDef a;\nDMA_HandleTypeDef b;\n"
        "void f(void) {\n"
        "  a.Instance = DMA2_Stream0;\n  a.Init.Channel = DMA_CHANNEL_0;\n"
        "  b.Instance = DMA2_Stream0;\n  b.Init.Channel = DMA_CHANNEL_0;\n"
        "}\n", encoding="utf-8")
    issues, unknowns = project_scan.scan_dma(str(tmp_path))
    assert not any(i["rule_id"] == "DMA-CONFLICT-001" for i in issues)
    assert unknowns, "供应商目录被跳过时应说明没有找到工程代码"
