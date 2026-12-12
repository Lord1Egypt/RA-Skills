"""
DocGuard AI — OpenVINO model conversion.

Converts a HuggingFace model into OpenVINO IR (.xml + .bin) for fast,
local inference on Intel CPU / GPU / NPU.

Pipeline:
    PyTorch / HF weights  ->  OpenVINO IR  ->  OpenVINO Runtime

Usage:
    # LLM (Qwen3 / Qwen2.5), INT4 weight-compression
    python scripts/convert_model.py --model Qwen/Qwen3-8B --out .openvino/llm --int4

    # Embedding model
    python scripts/convert_model.py --model BAAI/bge-small-zh --out .openvino/embedding

    # From a local directory instead of HF hub id
    python scripts/convert_model.py --model ./my-qwen --out .openvino/llm --int4

    # Pre-flight: 依赖、磁盘、内存、目标设备能力检测（不真正转换）
    python scripts/convert_model.py --model Qwen/Qwen3-8B --out .openvino/llm --int4 --dry-run

Notes:
    * Requires: openvino >= 2024.4, optimum-intel >= 1.18, transformers, torch, (可选) nncf
    * --int4 优先使用 OVWeightQuantizationConfig(bits=4)；新 optimum-intel
      已废弃 "mode: int4" 字典风格。
    * --device 真实生效：传给 OVModelForCausalLM.from_pretrained(..., device=...)，
      而非默认 CPU 然后运行时再切。
    * --trust-remote-code 默认开启，Qwen3/ChatGLM 等都需要。

历史修复：
  - 旧版 `quantization_config={"mode": "int4"}` 在 optimum-intel >= 1.20 已废弃，
    现统一使用 OVWeightQuantizationConfig(bits=4)；若导入失败则回退 dict。
  - 旧版 `--device` 形同虚设（硬编码 CPU），现在真传给 from_pretrained。
  - 旧版缺 --dry-run：转换失败的常见原因（缺依赖/磁盘/显存不足）只能事后查；
    现支持零依赖预检（psutil 通过则检查，否则跳过内存项）。
"""
from __future__ import annotations

import sys

# Windows-safe UTF-8 output (mandatory per local-ai-skill-authoring best practices).
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

import argparse
import shutil
import sys as _sys
from pathlib import Path


# INT4 weight compression 推荐的安全阈值：模型大小 × 1.2 的 RAM 余量。
_RAM_FACTOR = 1.2


def parse_args():
    p = argparse.ArgumentParser(description="Convert HF model to OpenVINO IR")
    p.add_argument("--model", required=True, help="HF model id or local path")
    p.add_argument("--out", required=True, help="Output directory for IR")
    p.add_argument("--int4", action="store_true",
                   help="Apply INT4 weight compression (LLM only)")
    p.add_argument("--task", default="text-generation",
                   help="optimum task, e.g. text-generation / feature-extraction")
    p.add_argument("--device", default="CPU",
                   help="Target device hint (CPU/GPU/NPU), passed to from_pretrained")
    p.add_argument("--trust-remote-code", action="store_true", default=True,
                   help="Pass trust_remote_code=True (Qwen3 / ChatGLM etc.)")
    p.add_argument("--dry-run", action="store_true",
                   help="Pre-flight checks only (no real conversion)")
    return p.parse_args()


# ---------------------------------------------------------------------------
# 预检
# ---------------------------------------------------------------------------
def _precheck(args) -> int:
    """零依赖预检：依赖 + 磁盘 + 内存（psutil 可选）。返回 0=可继续，1=有问题。"""
    print("=" * 70)
    print("[dry-run] DocGuard 模型转换预检")
    print("=" * 70)
    ok = True

    # 1) 依赖
    deps = {
        "openvino": "OpenVINO 运行时 + IR 导出",
        "optimum": "optimum-intel（HF→OV 桥）",
        "transformers": "HF 模型加载",
        "torch": "PyTorch",
    }
    print("[1/4] Python 依赖检查")
    for mod, desc in deps.items():
        try:
            m = __import__(mod)
            print("  ✓ %-15s %s (%s)" % (mod, desc, getattr(m, "__version__", "?")))
        except ImportError:
            print("  ✗ %-15s %s —— 缺失" % (mod, desc))
            ok = False
    if args.int4:
        try:
            import nncf  # noqa: F401
            print("  ✓ %-15s NNCF INT4 量化" % "nncf")
        except ImportError:
            print("  ! %-15s NNCF —— 缺失；将回退到 dict 风格 quantization_config"
                  "（optimum-intel >= 1.20 推荐 NNCF）" % "nncf")
            # 不视为 hard fail：dict 也能跑

    # 2) 模型源
    print("\n[2/4] 模型源检查")
    src = Path(args.model)
    if src.exists():
        print("  ✓ 本地目录存在：%s" % src)
        try:
            sz = sum(f.stat().st_size for f in src.rglob("*") if f.is_file())
            print("    大小：%.2f GB" % (sz / 1024 ** 3))
        except Exception:
            pass
    else:
        print("  ! 本地目录不存在，将走 HF Hub 下载：%s" % args.model)
        try:
            import huggingface_hub  # noqa: F401
            print("    ✓ huggingface-hub 已安装，可走 HF 下载")
        except ImportError:
            print("    ✗ huggingface-hub 缺失，无法在线下载")
            ok = False

    # 3) 输出磁盘
    print("\n[3/4] 输出磁盘检查")
    out = Path(args.out)
    try:
        out.mkdir(parents=True, exist_ok=True)
        usage = shutil.disk_usage(out)
        free_gb = usage.free / 1024 ** 3
        print("  ✓ 输出目录：%s" % out.resolve())
        print("    可用空间：%.2f GB" % free_gb)
        if free_gb < 5:
            print("    ✗ 可用空间 < 5 GB，7B INT4 至少需要 ~5 GB")
            ok = False
    except Exception as exc:
        print("  ✗ 无法创建/检查输出目录：%s" % exc)
        ok = False

    # 4) 内存（可选）
    print("\n[4/4] 系统内存检查")
    try:
        import psutil  # type: ignore
        mem = psutil.virtual_memory()
        total_gb = mem.total / 1024 ** 3
        avail_gb = mem.available / 1024 ** 3
        print("  ✓ 总内存 %.1f GB / 可用 %.1f GB" % (total_gb, avail_gb))
        # 7B FP16 约 14GB；INT4 约 5GB。给个保守建议。
        if avail_gb < 8:
            print("    ! 可用内存 < 8 GB；INT4 转换可能 OOM，建议关闭其他大程序")
    except ImportError:
        print("  - psutil 未安装，跳过内存检查（pip install psutil 可启用）")

    print("\n" + "=" * 70)
    if ok:
        print("[dry-run] OK —— 可继续执行转换")
        print("若需一键安装 optimum-intel + 转换依赖：")
        print("    python scripts/convert_model.py --model X --out Y --int4 --dry-run")
        print("    pip install optimum-intel nncf")
        return 0
    else:
        print("[dry-run] FAIL —— 请先解决上述 ✗ 项")
        return 1


# ---------------------------------------------------------------------------
# 转换
# ---------------------------------------------------------------------------
def _build_quantization_config():
    """构造 INT4 quantization_config，优先用 OVWeightQuantizationConfig。"""
    try:
        from optimum.intel import OVWeightQuantizationConfig  # type: ignore
        return OVWeightQuantizationConfig(bits=4, group_size=128, ratio=1.0)
    except Exception:
        # 回退到 dict（旧 optimum-intel 仍能识别）
        return {"bits": 4, "group_size": 128, "ratio": 1.0}


def convert_int4_llm(args):
    from optimum.intel import OVModelForCausalLM  # noqa: F401

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("[convert] LLM -> INT4 -> %s (device=%s)" % (out, args.device))
    print("[convert] quantization_config = %s" % _build_quantization_config())
    model = OVModelForCausalLM.from_pretrained(
        args.model,
        export=True,
        load_in_8bit=False,
        quantization_config=_build_quantization_config(),
        device=args.device,
        trust_remote_code=args.trust_remote_code,
    )
    model.save_pretrained(str(out))
    print("[convert] saved INT4 IR to %s" % out)


def convert_fp16_llm(args):
    from optimum.intel import OVModelForCausalLM  # noqa: F401

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("[convert] LLM -> FP16 -> %s (device=%s)" % (out, args.device))
    model = OVModelForCausalLM.from_pretrained(
        args.model,
        export=True,
        device=args.device,
        trust_remote_code=args.trust_remote_code,
    )
    model.save_pretrained(str(out))
    print("[convert] saved FP16 IR to %s" % out)


def convert_embedding(args):
    from optimum.intel import OVModelForFeatureExtraction  # noqa: F401

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("[convert] Embedding -> %s" % out)
    model = OVModelForFeatureExtraction.from_pretrained(
        args.model,
        export=True,
        trust_remote_code=args.trust_remote_code,
    )
    model.save_pretrained(str(out))
    print("[convert] saved embedding IR to %s" % out)


def main():
    args = parse_args()

    # 预检路径：仅检查不转换
    if args.dry_run:
        return _precheck(args)

    try:
        if args.task == "feature-extraction":
            convert_embedding(args)
        elif args.int4:
            convert_int4_llm(args)
        else:
            convert_fp16_llm(args)
        return 0
    except ImportError as e:
        print("缺少依赖，请先安装：")
        print("    pip install openvino optimum-intel transformers torch")
        if args.int4:
            print("    pip install nncf    # INT4 量化（推荐）")
        print("    python scripts/convert_model.py --model X --out Y --int4 --dry-run")
        print("    # 上面 --dry-run 会逐项提示缺什么")
        print("  详情: %s" % e)
        return 1
    except Exception as e:  # pragma: no cover
        print("转换失败：%s" % e)
        print("提示：先用 --dry-run 检查依赖/磁盘/内存，再确认 --device 与驱动匹配。")
        return 1


if __name__ == "__main__":
    _sys.exit(main())