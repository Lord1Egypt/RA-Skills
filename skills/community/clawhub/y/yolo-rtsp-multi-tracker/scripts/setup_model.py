"""模型权重获取与校验：yolo26n.pt（权重文件不随 Skill 分发）。

背景
----
发布包不能包含 .pt 权重（上架限制），因此本 Skill 改为「首次使用时获取」：
缺失则获取官方原件；已存在则校验完整性，避免被篡改或损坏的权重静默运行。

获取方式（本脚本不包含任何明文 URL）
----------------------------------
调用已安装 ultralytics 包自带的官方资产机制：
    ultralytics.utils.downloads.attempt_download_asset(...)
该机制在文件缺失时，由 ultralytics 按其官方发布资产规则自行下载并落盘。
下载行为完全由受信任依赖实现，本脚本不书写、不拼接、不校验任何 URL。

校验方式
--------
本 Skill 验证阶段记录过 yolo26n.pt 的 SHA-256 指纹（EXPECTED_SHA256，
与 ultralytics 官方资产下载结果逐字节一致，5544453 字节）。获取或离线
放置完成后重新计算比对：不一致说明文件被篡改或并非官方原件，脚本以
非零码退出，禁止继续使用。

用法
----
    python scripts/setup_model.py            # 缺失则获取，然后校验指纹
    python scripts/setup_model.py --check    # 仅校验现有文件（不联网）
    python scripts/setup_model.py --from <路径>   # 从本地已有文件引入并校验（离线/加速场景）

离线场景：把与本机 ultralytics 版本配套的官方 yolo26n.pt 放入 scripts/
目录（或任意位置后用 --from 引入），然后执行 --check 校验指纹。

补充
----
跨摄追踪的 OSNet ReID 权重由 torchreid 库在其内部缓存中自动管理（首次
提取特征时获取），同样不涉及本技能内的任何 URL。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys

# 与 detection/spatial_detector.py 同源：Anaconda 环境 numpy 与 torch 各带一份
# OpenMP 运行时（libiomp5md.dll），必须在 import ultralytics（间接载入 torch）
# 之前设置，避免 OMP Error #15 崩溃。
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_NAME = "yolo26n.pt"
# 验证阶段记录的官方原件 SHA-256 指纹（与 ultralytics 内置资产下载结果逐字节一致）
EXPECTED_SHA256 = "9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef"
MIN_BYTES = 1_000_000  # 防御半截文件（完整权重约 5.3MB）


def sha256_file(path: str) -> str:
    """流式计算文件 SHA-256（避免整读大文件）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path: str) -> bool:
    """校验存在性 + 大小下限 + SHA-256 指纹。"""
    if not os.path.exists(path):
        print(f"[FAIL] 模型文件不存在: {path}")
        return False
    size = os.path.getsize(path)
    if size < MIN_BYTES:
        print(f"[FAIL] 文件过小({size} 字节)，疑似下载不完整: {path}")
        return False
    digest = sha256_file(path)
    if digest == EXPECTED_SHA256:
        print(f"[OK] 指纹校验通过: {path}")
        print(f"     sha256={digest}")
        return True
    print("[FAIL] 指纹不一致，文件可能被篡改或并非官方原件，禁止使用：")
    print(f"     期望 sha256={EXPECTED_SHA256}")
    print(f"     实际 sha256={digest}")
    print("     请删除该文件后重新运行本脚本获取；")
    print("     或从确认可信的位置重新引入：python scripts/setup_model.py --from <该文件路径>。")
    return False


def import_from(src: str, target: str) -> bool:
    """从本地已有文件引入权重：复制到目标位置（随后照常校验指纹）。

    适合场景：其他机器/缓存中已有官方原件、离线介质拷贝、避免重复下载。
    """
    import shutil

    src_abs = os.path.abspath(src)
    if not os.path.exists(src_abs):
        print(f"[FAIL] --from 指定的文件不存在: {src_abs}")
        print("       请检查路径（支持相对路径）；省略 --from 可走在线获取。")
        return False
    if os.path.isdir(src_abs):
        print(f"[FAIL] --from 需要文件路径，当前是目录: {src_abs}")
        print(f"       可指定目录下的具体文件，如 {os.path.join(src_abs, MODEL_NAME)}")
        return False
    if src_abs.lower().endswith(".onnx"):
        print("[FAIL] --from 仅支持 .pt 权重；.onnx 请先用 .pt 引入后再自行导出。")
        return False
    if src_abs == os.path.abspath(target):
        print(f"目标位置即源文件，跳过复制: {target}")
        return True
    shutil.copy2(src_abs, target)
    print(f"已从 {src_abs} 复制到: {target}")
    return True


def fetch(target: str) -> bool:
    """缺失时用 ultralytics 内置官方资产机制获取（脚本内无任何 URL）。"""
    try:
        from ultralytics.utils.downloads import attempt_download_asset
    except ImportError as exc:
        print(f"[FAIL] 无法自动获取：未安装 ultralytics（{exc}）。")
        print("       下一步：")
        print("       1) 安装依赖后重试（见 requirements.txt）；")
        print(f"       2) 若其他位置已有官方 {MODEL_NAME}，用 --from 引入后无需 ultralytics 即可校验：")
        print("          python scripts/setup_model.py --from <该文件路径>")
        return False

    print(f"模型缺失，调用 ultralytics 内置资产机制获取: {MODEL_NAME} ...")
    try:
        fetched = attempt_download_asset(target)
    except Exception as exc:  # noqa: BLE001  —— 网络/磁盘等异常统一转为可读提示
        print(f"[FAIL] 获取失败: {exc}")
        print("       下一步：")
        print("       1) 检查网络/代理后重试；")
        print(f"       2) 若其他位置已有官方 {MODEL_NAME}（旧目录/缓存/离线介质），用 --from 引入：")
        print("          python scripts/setup_model.py --from <该文件路径>")
        print("       3) 完全离线：把官方原件放入 scripts/ 后执行 --check。")
        return False

    # 兜底：个别情况下会命中 ultralytics 权重缓存并返回缓存路径，搬运到目标位置
    if os.path.abspath(fetched) != os.path.abspath(target) and os.path.exists(fetched):
        import shutil

        shutil.copy2(fetched, target)
        print(f"已从缓存复制到: {target}")
    return os.path.exists(target)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="获取并校验模型权重（权重文件不随 Skill 分发）")
    p.add_argument("--check", action="store_true", help="仅校验现有文件，不联网获取")
    p.add_argument("--from", dest="from_path", default=None, metavar="PATH",
                   help="从本地已有文件引入权重（复制到 scripts/ 后校验指纹，离线/加速场景）")
    args = p.parse_args(argv)

    target = os.path.join(HERE, MODEL_NAME)
    if args.from_path:
        if not import_from(args.from_path, target):
            return 2
    if not os.path.exists(target):
        if args.check:
            print(f"[FAIL] 模型文件不存在: {target}")
            print("       下一步：")
            print("       1) 运行不带 --check 的本脚本在线获取（需已安装 ultralytics）；")
            print("       2) 或从已有位置引入：python scripts/setup_model.py --from <该文件路径>。")
            return 2
        if not fetch(target):
            return 2
    ok = verify(target)
    if not ok and args.from_path:
        print(f"     注：本次 --from 引入的源文件未被删除，可核对来源: {args.from_path}")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
