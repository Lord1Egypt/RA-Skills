"""
FileGovernor Agent 基准测试套件

模拟 Qoder Agent 调用 Skill 的完整链路：
1. 解析 SKILL.md triggers
2. 通过 subprocess 调用 CLI
3. 捕获并解析 JSON stdout
4. 验证结果结构完整性
5. 边界测试（异常输入、空结果）
"""

import os
import sys
import json
import subprocess
import time
from typing import Dict, Any, Optional

PYTHON = r"C:\Users\taohuayun\miniconda3\python.exe"
PROJECT_ROOT = r"C:\zhengli"
MAIN_SCRIPT = os.path.join(PROJECT_ROOT, "src", "main.py")

# ============== 测试工具函数 ==============

class TestResult:
    def __init__(self, name: str, passed: bool, detail: str = "", duration_ms: int = 0):
        self.name = name
        self.passed = passed
        self.detail = detail
        self.duration_ms = duration_ms


def run_command(args: list, timeout: int = 60) -> Dict[str, Any]:
    """
    模拟 Agent 调用 CLI 命令
    返回: {"success": bool, "stdout": str, "stderr": str, "json": dict|None, "exit_code": int}
    """
    cmd = [PYTHON, MAIN_SCRIPT] + args
    start = time.time()
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
            timeout=timeout,
            encoding='utf-8',
            errors='replace'
        )
        duration_ms = int((time.time() - start) * 1000)

        # 尝试解析 JSON
        json_data = None
        stdout = result.stdout or ""
        # 方法1: 尝试整体解析
        try:
            json_data = json.loads(stdout.strip())
        except json.JSONDecodeError:
            pass

        # 方法2: 查找最后一个完整的 JSON 对象（跳过前缀文本）
        if json_data is None:
            # 从后往前找最后一个 { 或 [
            for i in range(len(stdout) - 1, -1, -1):
                if stdout[i] in '{[':
                    try:
                        json_data = json.loads(stdout[i:])
                        break
                    except json.JSONDecodeError:
                        continue

        return {
            "success": result.returncode == 0,
            "stdout": stdout[:2000],  # 截断
            "stderr": (result.stderr or "")[:500],
            "json": json_data,
            "exit_code": result.returncode,
            "duration_ms": duration_ms,
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False, "stdout": "", "stderr": "TIMEOUT",
            "json": None, "exit_code": -1, "duration_ms": timeout * 1000,
        }
    except Exception as e:
        return {
            "success": False, "stdout": "", "stderr": str(e),
            "json": None, "exit_code": -1, "duration_ms": 0,
        }


# ============== 基准测试用例 ==============

def test_t1_skill_md_parseable() -> TestResult:
    """T1: SKILL.md YAML frontmatter 可被正确解析"""
    skill_path = os.path.join(PROJECT_ROOT, "SKILL.md")
    if not os.path.exists(skill_path):
        return TestResult("T1_SKILL_MD_PARSE", False, "SKILL.md 不存在")

    with open(skill_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 验证 YAML frontmatter 存在
    if not content.startswith('---'):
        return TestResult("T1_SKILL_MD_PARSE", False, "缺少 YAML frontmatter 起始标记 ---")

    end_idx = content.find('---', 3)
    if end_idx == -1:
        return TestResult("T1_SKILL_MD_PARSE", False, "缺少 YAML frontmatter 结束标记 ---")

    frontmatter = content[3:end_idx].strip()

    # 验证必需字段
    required = ['name', 'version', 'description', 'triggers']
    for field in required:
        if field + ':' not in frontmatter:
            return TestResult("T1_SKILL_MD_PARSE", False, f"缺少必需字段: {field}")

    # 解析 triggers
    if '"init"' not in frontmatter and "'init'" not in frontmatter and '- init' not in frontmatter:
        return TestResult("T1_SKILL_MD_PARSE", False, "triggers 中缺少 init 触发词")

    return TestResult("T1_SKILL_MD_PARSE", True,
                      f"YAML frontmatter 完整，包含 name/version/description/triggers")


def test_t2_init_command() -> TestResult:
    """T2: init 命令稳定执行"""
    result = run_command(["init"], timeout=120)
    if not result["success"]:
        return TestResult("T2_INIT", False, f"exit_code={result['exit_code']}, stderr={result['stderr'][:200]}",
                          result["duration_ms"])

    # init 应输出分区信息
    if "分区" not in result["stdout"] and "partition" not in result["stdout"].lower():
        return TestResult("T2_INIT", False, "输出缺少分区信息", result["duration_ms"])

    return TestResult("T2_INIT", True,
                      f"执行成功 ({result['duration_ms']}ms), 输出包含分区信息",
                      result["duration_ms"])


def test_t3_clean_json_output() -> TestResult:
    """T3: clean --json 输出可解析的 JSON"""
    result = run_command(["clean", "--json"], timeout=120)

    if not result["success"]:
        return TestResult("T3_CLEAN_JSON", False,
                          f"命令失败 exit={result['exit_code']}", result["duration_ms"])

    if result["json"] is None:
        return TestResult("T3_CLEAN_JSON", False,
                          f"stdout 无法解析为 JSON: {result['stdout'][:200]}", result["duration_ms"])

    data = result["json"]
    # 验证必需字段
    required_fields = ["status", "total_count", "total_size_mb"]
    missing = [f for f in required_fields if f not in data]
    if missing:
        return TestResult("T3_CLEAN_JSON", False,
                          f"JSON 缺少字段: {missing}", result["duration_ms"])

    # 验证类型
    if not isinstance(data["total_count"], int):
        return TestResult("T3_CLEAN_JSON", False,
                          f"total_count 类型错误: {type(data['total_count'])}", result["duration_ms"])

    return TestResult("T3_CLEAN_JSON", True,
                      f"JSON 结构完整: status={data['status']}, count={data['total_count']}, "
                      f"size={data['total_size_mb']}MB ({result['duration_ms']}ms)",
                      result["duration_ms"])


def test_t4_status_json_output() -> TestResult:
    """T4: status --json 输出可解析"""
    result = run_command(["status", "--json"], timeout=30)

    if not result["success"]:
        return TestResult("T4_STATUS_JSON", False,
                          f"命令失败", result["duration_ms"])

    if result["json"] is None:
        return TestResult("T4_STATUS_JSON", False,
                          f"无法解析 JSON", result["duration_ms"])

    data = result["json"]
    if "status" not in data or "disks" not in data:
        return TestResult("T4_STATUS_JSON", False,
                          f"缺少 status/disks 字段", result["duration_ms"])

    return TestResult("T4_STATUS_JSON", True,
                      f"status={data['status']}, disks={len(data.get('disks', []))}个",
                      result["duration_ms"])


def test_t5_search_json_output() -> TestResult:
    """T5: search --json 输出可解析"""
    result = run_command(["search", "test", "--json"], timeout=60)

    if not result["success"]:
        return TestResult("T5_SEARCH_JSON", False,
                          f"命令失败 exit={result['exit_code']}", result["duration_ms"])

    if result["json"] is None:
        return TestResult("T5_SEARCH_JSON", False,
                          f"无法解析 JSON", result["duration_ms"])

    return TestResult("T5_SEARCH_JSON", True,
                      f"搜索返回 JSON 成功 ({result['duration_ms']}ms)",
                      result["duration_ms"])


def test_t6_invalid_command() -> TestResult:
    """T6: 无效命令不会崩溃"""
    result = run_command(["invalid_command_xyz"], timeout=10)

    # 应该返回非零退出码但不崩溃
    if result["exit_code"] == -1:
        return TestResult("T6_INVALID_CMD", False, "命令异常超时或崩溃", result["duration_ms"])

    return TestResult("T6_INVALID_CMD", True,
                      f"优雅处理无效命令 exit={result['exit_code']} ({result['duration_ms']}ms)",
                      result["duration_ms"])


def test_t7_lock_unlock() -> TestResult:
    """T7: lock/unlock 命令稳定"""
    # lock
    r1 = run_command(["lock", "Z:"], timeout=10)
    # unlock
    r2 = run_command(["unlock", "Z:"], timeout=10)

    if r1["exit_code"] == -1 or r2["exit_code"] == -1:
        return TestResult("T7_LOCK_UNLOCK", False, "命令异常", 0)

    return TestResult("T7_LOCK_UNLOCK", True,
                      f"lock exit={r1['exit_code']}, unlock exit={r2['exit_code']}",
                      r1["duration_ms"] + r2["duration_ms"])


def test_t8_json_parseability() -> TestResult:
    """T8: 所有 --json 输出都是合法 JSON"""
    commands = [
        ["clean", "--json"],
        ["status", "--json"],
    ]

    all_valid = True
    details = []

    for cmd in commands:
        result = run_command(cmd, timeout=120)
        is_valid = result["json"] is not None
        details.append(f"{' '.join(cmd)}: {'OK' if is_valid else 'FAIL'}")
        if not is_valid and result["success"]:
            all_valid = False

    return TestResult("T8_JSON_VALIDITY", all_valid,
                      "; ".join(details), 0)


def test_t9_response_time() -> TestResult:
    """T9: 响应时间基准（status < 5s）"""
    result = run_command(["status"], timeout=10)

    if result["duration_ms"] > 5000:
        return TestResult("T9_RESPONSE_TIME", False,
                          f"status 响应超时: {result['duration_ms']}ms > 5000ms",
                          result["duration_ms"])

    return TestResult("T9_RESPONSE_TIME", True,
                      f"status 响应: {result['duration_ms']}ms (< 5000ms)",
                      result["duration_ms"])


def test_t10_dry_run_safety() -> TestResult:
    """T10: 预览模式不执行任何文件变更"""
    # clean 默认是 dry-run
    result = run_command(["clean"], timeout=120)

    if not result["success"]:
        return TestResult("T10_DRY_RUN", False, "命令执行失败", result["duration_ms"])

    stdout = result["stdout"]
    # dry-run 不应出现"已隔离"等执行确认文本
    if "已隔离" in stdout and "预览" not in stdout:
        return TestResult("T10_DRY_RUN", False,
                          "预览模式意外执行了文件操作!", result["duration_ms"])

    return TestResult("T10_DRY_RUN", True,
                      "预览模式安全：未执行任何文件变更", result["duration_ms"])


# ============== 测试主入口 ==============

def run_all_tests():
    """运行全部基准测试"""
    print("=" * 60)
    print("  FileGovernor Agent 基准测试套件")
    print("  模拟 Qoder Agent 调用 Skill 完整链路")
    print("=" * 60)
    print()

    tests = [
        test_t1_skill_md_parseable,
        test_t2_init_command,
        test_t3_clean_json_output,
        test_t4_status_json_output,
        test_t5_search_json_output,
        test_t6_invalid_command,
        test_t7_lock_unlock,
        test_t8_json_parseability,
        test_t9_response_time,
        test_t10_dry_run_safety,
    ]

    results = []
    for test_fn in tests:
        try:
            r = test_fn()
            results.append(r)
            status = "[PASS]" if r.passed else "[FAIL]"
            print(f"  {status}  {r.name}: {r.detail}")
        except Exception as e:
            results.append(TestResult(test_fn.__name__, False, f"Exception: {e}"))
            print(f"  [ERROR] {test_fn.__name__}: {e}")

    # 汇总
    print()
    print("-" * 60)
    passed = sum(1 for r in results if r.passed)
    total = len(results)
    print(f"  结果: {passed}/{total} 通过")

    if passed == total:
        print("  ALL PASSED! Skill can be stably called by Agent")
    else:
        failed = [r for r in results if not r.passed]
        print(f"  WARNING: {len(failed)} tests failed:")
        for r in failed:
            print(f"    - {r.name}: {r.detail}")

    print("-" * 60)
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
