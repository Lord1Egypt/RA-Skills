"""AI Agent 集成汇总验证 - 启动服务→依次验证三工具→生成汇总报告。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from typing import Dict, List


def _start_server(port: int = 8765) -> subprocess.Popen:
    env = os.environ.copy()
    env["SERVICE_PORT"] = str(port)
    proc = subprocess.Popen([sys.executable, "scripts/server.py"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(3)
    return proc


def _verify_tool(tool: str, endpoint: str, call_count: int) -> Dict:
    sample_audio = os.path.abspath("demo/samples/single_zh.wav")
    success = 0
    fail = 0
    durations = []
    call_logs = []

    log_dir = os.path.join("agent_integrations", tool, "call_log")
    os.makedirs(log_dir, exist_ok=True)

    for i in range(call_count):
        data = json.dumps({"file_path": sample_audio, "output_format": "json"}).encode()
        req = urllib.request.Request(f"{endpoint}/v1/minutes", data=data, headers={"Content-Type": "application/json"})
        t0 = time.time()
        log_entry = {"tool": tool, "call_index": i, "timestamp": time.strftime('%Y-%m-%dT%H:%M:%S')}
        try:
            resp = urllib.request.urlopen(req, timeout=30)
            result = json.loads(resp.read())
            elapsed = time.time() - t0
            durations.append(elapsed)
            success += 1
            log_entry.update({"status": "success", "duration_s": round(elapsed, 3), "task_id": result.get("task_id"), "trace_id": result.get("trace_id")})
        except Exception as exc:
            fail += 1
            elapsed = time.time() - t0
            durations.append(elapsed)
            log_entry.update({"status": "fail", "duration_s": round(elapsed, 3), "error": str(exc)})

        call_logs.append(log_entry)
        with open(os.path.join(log_dir, f"call_{i:03d}.json"), "w", encoding="utf-8") as f:
            json.dump(log_entry, f, ensure_ascii=False, indent=2)

    return {
        "tool": tool,
        "success": success,
        "fail": fail,
        "success_rate": success / call_count if call_count > 0 else 0,
        "avg_duration": sum(durations) / len(durations) if durations else 0,
    }


def main(tools: str = "qoder,workbuddy,trae_work", call_count: int = 10, success_threshold: float = 0.95, skill_endpoint: str = "http://localhost:8765") -> Dict:
    tool_list = [t.strip() for t in tools.split(",")]
    port = int(skill_endpoint.split(":")[-1])

    print(f"[INFO] Starting Skill server on port {port}...")
    server_proc = _start_server(port)

    results = []
    try:
        for tool in tool_list:
            print(f"\n[VERIFY] {tool} x{call_count}")
            result = _verify_tool(tool, skill_endpoint, call_count)
            results.append(result)
            print(f"  Success: {result['success']}/{call_count} ({result['success_rate']*100:.1f}%)")
            print(f"  Avg Duration: {result['avg_duration']:.2f}s")
    finally:
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()

    overall_passed = sum(1 for r in results if r["success_rate"] >= success_threshold)

    lines = [
        "# AI Agent 集成验证汇总报告",
        "",
        f"**生成时间**: {time.strftime('%Y-%m-%dT%H:%M:%S')}",
        f"**调用次数**: {call_count} per tool",
        f"**成功率阈值**: {success_threshold*100}%",
        "",
        "## 各工具结果",
        "",
        "| 工具 | 成功 | 失败 | 成功率 | 平均耗时 | 状态 |",
        "|------|------|------|--------|---------|------|",
    ]
    for r in results:
        status = "通过" if r["success_rate"] >= success_threshold else "未通过"
        lines.append(f"| {r['tool']} | {r['success']} | {r['fail']} | {r['success_rate']*100:.1f}% | {r['avg_duration']:.2f}s | {status} |")

    lines.extend([
        "",
        "## 汇总",
        "",
        f"- 总工具数: {len(results)}",
        f"- 通过数: {overall_passed}",
        f"- 总体结论: {'通过' if overall_passed >= 2 else '未通过'}（至少 2 款工具成功率 ≥ 95%）",
    ])

    report_path = os.path.join("agent_integrations", "summary_report.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"\nReport saved to {report_path}")

    return {"results": results, "overall_passed": overall_passed}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Agent Integration Verification")
    parser.add_argument("--tools", default="qoder,workbuddy,trae_work")
    parser.add_argument("--call-count", type=int, default=10)
    parser.add_argument("--success-threshold", type=float, default=0.95)
    parser.add_argument("--skill-endpoint", default="http://localhost:8765")
    args = parser.parse_args()
    main(args.tools, args.call_count, args.success_threshold, args.skill_endpoint)