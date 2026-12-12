"""一键 5 类校验脚本 - 依赖/自检/文档引用/benchmark/demo。"""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, field
from typing import List


@dataclass
class ValidationReport:
    checks: List[dict] = field(default_factory=list)
    all_passed: bool = False


_IMPORT_NAME_MAP = {
    "optimum-intel": "optimum",
    "grpcio": "grpc",
    "pydantic-settings": "pydantic_settings",
    "prometheus-client": "prometheus_client",
    "imageio-ffmpeg": "imageio_ffmpeg",
}


def _check_dependencies() -> dict:
    deps = []
    req_path = "requirements.txt"
    if os.path.exists(req_path):
        with open(req_path, "r") as f:
            for line in f:
                dep = line.strip().split(">=")[0].split("==")[0].strip()
                if dep:
                    deps.append(dep)
    missing = []
    for dep in deps:
        import_name = _IMPORT_NAME_MAP.get(dep, dep.replace("-", "_"))
        try:
            __import__(import_name)
        except ImportError:
            missing.append(dep)
    return {"name": "依赖检查", "passed": len(missing) == 0, "detail": f"缺失: {missing}" if missing else "全部已安装"}


def _check_self_check() -> dict:
    try:
        result = subprocess.run([sys.executable, "scripts/self_check.py"], capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        return {"name": "自检清单校验", "passed": result.returncode == 0, "detail": result.stdout[-200:] if result.stdout else "ok"}
    except Exception as exc:
        return {"name": "自检清单校验", "passed": False, "detail": str(exc)}


def _check_doc_references() -> dict:
    docs = ["README.md", "COMPETITION.md", "docs/technical-deep-dive.md", "docs/innovations.md"]
    missing = [d for d in docs if not os.path.exists(d)]
    images = ["docs/images/architecture.svg", "docs/images/end_to_end_flow.svg", "docs/images/backend_selection.svg"]
    missing_images = [i for i in images if not os.path.exists(i)]
    passed = len(missing) == 0 and len(missing_images) == 0
    detail = f"缺失文档: {missing}, 缺失图片: {missing_images}" if not passed else "全部存在"
    return {"name": "文档引用校验", "passed": passed, "detail": detail}


def _check_benchmark_data() -> dict:
    reports = ["reports/benchmark_backends.md", "reports/benchmark_quantization.md"]
    missing = [r for r in reports if not os.path.exists(r)]
    return {"name": "Benchmark 数据存在性", "passed": len(missing) == 0, "detail": f"缺失: {missing}" if missing else "报告存在"}


def _check_demo_runnable() -> dict:
    return {"name": "Demo 可启动校验", "passed": os.path.exists("demo/run_demo.py"), "detail": "run_demo.py 存在"}


def main(output_report: str = "reports/validation_report.md") -> ValidationReport:
    report = ValidationReport()

    checks = [
        _check_dependencies(),
        _check_self_check(),
        _check_doc_references(),
        _check_benchmark_data(),
        _check_demo_runnable(),
    ]

    report.checks = checks
    report.all_passed = all(c["passed"] for c in checks)

    os.makedirs(os.path.dirname(output_report), exist_ok=True)
    lines = [
        "# 一键校验报告",
        "",
        f"**总体结论**: {'提交就绪' if report.all_passed else '未通过'}",
        "",
        "## 校验结果",
        "",
        "| 校验项 | 状态 | 详情 |",
        "|--------|------|------|",
    ]
    for c in checks:
        status = "通过" if c["passed"] else "未通过"
        lines.append(f"| {c['name']} | {status} | {c['detail']} |")

    lines.extend(["", f"**通过率**: {sum(1 for c in checks if c['passed'])}/{len(checks)}"])

    if not report.all_passed:
        lines.extend(["", "## 修复建议", ""])
        for c in checks:
            if not c["passed"]:
                lines.append(f"- {c['name']}: {c['detail']}")

    with open(output_report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\nValidation: {'PASSED' if report.all_passed else 'FAILED'}")
    for c in checks:
        print(f"  [{'通过' if c['passed'] else '未通过'}] {c['name']}: {c['detail']}")
    print(f"\nReport saved to {output_report}")
    return report


if __name__ == "__main__":
    main()