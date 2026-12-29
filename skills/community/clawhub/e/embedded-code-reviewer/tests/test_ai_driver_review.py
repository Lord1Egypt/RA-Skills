# -*- coding: utf-8 -*-
"""AI 生成驱动八维专项审查测试（pytest 或直接运行均可）。"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import reviewer as rv  # noqa: E402


def _ids(code):
    r = rv.review_code(code=code, ai_driver=True)
    return {i["rule_id"] for i in r["issues"]}, r["issues"]


def test_ai_driver_disabled_by_default_keeps_legacy_behavior():
    code = "void f(void){ while(!USART1->SR) {} HAL_I2C_Master_Transmit(&hi2c,1,0,1,100); assert(hw_init()); }"
    r_default = rv.review_code(code=code)
    assert not any(isinstance(i["rule_id"], int) and i["rule_id"] >= 100 for i in r_default["issues"])
    assert "ai_driver_review" not in r_default


def test_sample_clean_and_good_driver_have_zero_ai_issues():
    p = os.path.join(ROOT, "examples", "sample_clean.c")
    r = rv.review_code(file_path=p, ai_driver=True)
    assert r["issues"] == [], r["issues"]

    good = """
#include <stdint.h>
int hw_i2c_write(uint32_t addr, uint8_t b) {
    uint32_t start = HAL_GetTick();
    while (!(I2C1->SR1 & 1U)) {
        if ((HAL_GetTick() - start) > 5U) { return -2; }
    }
    int st = HAL_I2C_Master_Transmit(&hi2c, addr, &b, 1, 10);
    if (st != 0) { return -1; }
    return 0;
}
int app_boot(void) {
    int rc = hw_i2c_write(0x50, 3U);
    if (rc != 0) { return rc; }
    assert_config_ok(rc);
    return 0;
}
"""
    # 上面 assert_config_ok(rc) 是普通函数调用（不在 assert 内），不误报 R108
    ids, issues = _ids(good)
    ai_issues = [i for i in issues if isinstance(i["rule_id"], int) and i["rule_id"] >= 100]
    assert ai_issues == [], ai_issues


def test_all_eight_dimensions_positive_cases():
    # D1 注释 GPIOB 但代码写 AFIO（总纲 F103 实测案例）
    ids1, iss1 = _ids("// 使能 GPIOB 时钟\nRCC_APB2PeriphClockCmd(RCC_APB2Periph_AFIO, ENABLE);\nGPIOA->CRL = 0x33333333;\n")
    assert 101 in ids1 and any(i.get("evidence_level") == "confirmed_mismatch" for i in iss1)

    # D2 BRR 普通除法
    ids2, _ = _ids("void f(void){ USART1->BRR = (72000000 / 115200); }")
    assert 102 in ids2

    # D3 状态寄存器 |=
    ids3, _ = _ids("void f(void){ TIM2->SR |= TIM_SR_UIF; }")
    assert 103 in ids3

    # D4 无超时轮询
    ids4, _ = _ids("void f(void){ while (!(USART1->SR & 0x40)) { __NOP(); } }")
    assert 104 in ids4

    # D5 丢弃 HAL_I2C 返回值与恒 return 0
    ids5, _ = _ids("int drv_init(void){ HAL_I2C_Master_Transmit(&hi2c, 1, b, 2, 100); REG->CR = 1; return 0; }")
    assert 105 in ids5

    # D6 关中断里延时
    ids6, _ = _ids("void f(void){ __disable_irq(); x = 1; HAL_Delay(10); __enable_irq(); }")
    assert 106 in ids6

    # D7 低功耗前无 deinit
    ids7, _ = _ids("void f(void){ HAL_PWR_EnterSTOPMode(0, 0); }")
    assert 107 in ids7

    # D8 assert 副作用与 printf 未重定向
    ids8, iss8 = _ids("void f(void){ assert(i2c_init() == 0); printf(\"boot\\n\"); }")
    assert 108 in ids8 and any("NDEBUG" in i["description"] for i in iss8)


def test_negative_guards_reduce_false_positives():
    # 带 timeout 的 while 轮询不报 R104
    code_to = "void f(void){ uint32_t t = HAL_GetTick(); while (!(USART1->SR & 1U)) { if (HAL_GetTick() - t > 10) break; } }"
    ids, _ = _ids(code_to)
    assert 104 not in ids

    # 注释 GPIOB 且代码真使能 GPIOB 不报
    ids2, _ = _ids("// 使能 GPIOB 时钟\nRCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);")
    assert 101 not in ids2

    # if 语句内使用 HAL_I2C 返回值不报 R105
    ids3, _ = _ids("int f(void){ if (HAL_I2C_Master_Transmit(&hi2c,1,b,2,10) != HAL_OK) { return -1; } return 0; }")
    assert 105 not in ids3


def test_cli_ai_driver_flag_and_sample_clean_zero_exit():
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    # sample_clean.c 开 --ai-driver 依然退出码 0
    p1 = subprocess.run([sys.executable, os.path.join(ROOT, "reviewer.py"),
                         os.path.join(ROOT, "examples", "sample_clean.c"), "--ai-driver"],
                        capture_output=True, text=True, env=env)
    assert p1.returncode == 0, p1.stderr
    # 存量默认 G17 路径 sample_clean 不依赖 --ai-driver 也 0
    p2 = subprocess.run([sys.executable, os.path.join(ROOT, "reviewer.py"),
                         os.path.join(ROOT, "examples", "sample_clean.c")],
                        capture_output=True, text=True, env=env)
    assert p2.returncode == 0
    # 存量 test_reviewer.py 全套不回归
    p3 = subprocess.run([sys.executable, os.path.join(HERE, "test_reviewer.py")],
                        capture_output=True, text=True, env=env)
    assert p3.returncode == 0, p3.stdout[-500:] + p3.stderr[-500:]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("[PASS]", name)
    print("all tests passed")
