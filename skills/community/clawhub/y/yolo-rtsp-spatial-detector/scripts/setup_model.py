"""模型权重获取与校验：yolo26n.pt / yolo26n.onnx（权重文件不随 Skill 分发）。

背景
----
发布包不能包含 .pt / .onnx 权重（上架限制），因此本 Skill 改为「首次使用
时获取」：缺失则获取官方 .pt 并按需导出 .onnx；已存在则校验完整性，避免
被篡改或损坏的权重静默运行。

获取方式（本脚本不包含任何明文 URL）
----------------------------------
.pt：调用已安装 ultralytics 包自带的官方资产机制：
    ultralytics.utils.downloads.attempt_download_asset(...)
该机制在文件缺失时，由 ultralytics 按其官方发布资产规则自行下载并落盘。
下载行为完全由受信任依赖实现，本脚本不书写、不拼接、不校验任何 URL。
.onnx：官方不发布 .onnx 资产；由本脚本从已校验的 .pt 经 ultralytics
导出器（与 export_onnx.py 同参数）本地生成，全程离线、不涉及任何地址。

校验方式
--------
.pt：本 Skill 验证阶段记录过 yolo26n.pt 的 SHA-256 指纹（EXPECTED_SHA256，
与 ultralytics 官方资产下载结果逐字节一致，5544453 字节）。
.onnx：ONNX 导出会写入导出时间戳（date 元数据），文件字节不可逐位复现，
但语义内容可复现。故采用「语义指纹」：忽略元数据，对权重张量、图结构、
节点属性与输入输出签名做规范化 SHA-256（EXPECTED_ONNX_FP，验证阶段对
官方 .pt 的导出产物实测一致）。
获取或离线放置完成后重新计算比对：不一致说明文件被篡改或并非验证过的
产物，脚本以非零码退出，禁止继续使用。

用法
----
    python scripts/setup_model.py                 # 缺失则获取 .pt，然后校验指纹
    python scripts/setup_model.py --check         # 仅校验现有 .pt（不联网）
    python scripts/setup_model.py --from <路径>   # 从本地已有 .pt 引入并校验（离线/加速场景）
    python scripts/setup_model.py --onnx          # 确保 .pt 有效后导出 .onnx 并校验语义指纹
    python scripts/setup_model.py --onnx --check  # 仅校验现有 .onnx（不联网、不导出）

离线场景：把与本机 ultralytics 版本配套的官方 yolo26n.pt 放入 scripts/
目录（或任意位置后用 --from 引入），然后执行 --check 校验指纹。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys

# 与 spatial_detector.py 同源：Anaconda 环境 numpy 与 torch 各带一份 OpenMP
# 运行时（libiomp5md.dll），必须在 import ultralytics（间接载入 torch）
# 之前设置，避免 OMP Error #15 崩溃。
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_NAME = "yolo26n.pt"
ONNX_NAME = "yolo26n.onnx"
# 验证阶段记录的官方原件 SHA-256 指纹（与 ultralytics 内置资产下载结果逐字节一致）
EXPECTED_SHA256 = "9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef"
MIN_BYTES = 1_000_000  # 防御半截文件（完整权重约 5.3MB）
# 验证阶段记录的 ONNX 语义指纹（对官方 .pt 的导出产物实测一致；见 verify_onnx 说明）
EXPECTED_ONNX_FP = "b5a73639f645eab79bb896182bbc908eb44ac0f5250d13fecab57e54f4870abf"
MIN_ONNX_BYTES = 5_000_000  # 防御半截文件（完整 ONNX 约 9.9MB）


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
        print("[FAIL] --from 仅支持 .pt 权重；.onnx 由 --onnx 从 .pt 本地导出。")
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


def onnx_semantic_fingerprint(path: str) -> str:
    """计算 ONNX 语义指纹（忽略元数据；覆盖权重、图结构、节点属性与输入输出签名）。

    ONNX 导出会在元数据里写入导出时间戳（date），同一模型的两次导出文件
    字节并不逐位一致；但权重张量、计算图结构与节点属性完全可复现。本函数
    对这三者做规范化 SHA-256，作为可与验证阶段产物直接比对的指纹。
    """
    import onnx  # ultralytics 导出 ONNX 本身依赖它；校验环境需已安装

    m = onnx.load(path)
    h = hashlib.sha256()
    # 1) 权重：按 name 排序，纳入 name、dtype、dims 与数据字节
    for t in sorted(m.graph.initializer, key=lambda x: x.name):
        h.update(b"W:")
        h.update(t.name.encode())
        h.update(str(t.data_type).encode())
        h.update(str(tuple(t.dims)).encode())
        h.update(t.raw_data if t.raw_data else t.SerializeToString())
    # 2) 图节点：op_type + inputs + outputs + 属性（张量属性取数据字节）
    for nd in m.graph.node:
        h.update(b"N:")
        h.update(nd.op_type.encode())
        for s in nd.input:
            h.update(("i:" + s).encode())
        for s in nd.output:
            h.update(("o:" + s).encode())
        for a in sorted(nd.attribute, key=lambda x: x.name):
            h.update(("a:" + a.name).encode())
            if a.type == onnx.AttributeProto.TENSOR:
                h.update(a.t.raw_data if a.t.raw_data else a.t.SerializeToString())
            else:
                h.update(a.SerializeToString())
    # 3) 输入输出签名（排除权重型输入）
    init_names = {t.name for t in m.graph.initializer}
    for vi in list(m.graph.input) + list(m.graph.output):
        if vi.name in init_names:
            continue
        dims = [d.dim_value for d in vi.type.tensor_type.shape.dim]
        h.update(("IO:" + vi.name + str(dims)).encode())
    return h.hexdigest()


def verify_onnx(path: str, quiet: bool = False) -> bool:
    """校验 ONNX 产物：存在性 + 大小下限 + 语义指纹（需 onnx 库）。"""
    if not os.path.exists(path):
        if not quiet:
            print(f"[FAIL] ONNX 模型文件不存在: {path}")
        return False
    size = os.path.getsize(path)
    if size < MIN_ONNX_BYTES:
        if not quiet:
            print(f"[FAIL] 文件过小({size} 字节)，疑似导出不完整: {path}")
        return False
    try:
        digest = onnx_semantic_fingerprint(path)
    except ImportError:
        if not quiet:
            print("[FAIL] 无法校验：未安装 onnx 库（pip install onnx 后重试）。")
        return False
    except Exception as exc:  # noqa: BLE001 —— 解析失败统一转可读提示
        if not quiet:
            print(f"[FAIL] ONNX 解析失败（文件损坏或并非 ONNX 格式）: {exc}")
        return False
    if digest == EXPECTED_ONNX_FP:
        if not quiet:
            print(f"[OK] ONNX 语义指纹校验通过: {path}")
            print(f"     semantic_fp={digest}")
        return True
    if not quiet:
        print("[FAIL] ONNX 语义指纹不一致，文件可能被篡改或并非本 Skill 验证过的导出产物：")
        print(f"     期望 semantic_fp={EXPECTED_ONNX_FP}")
        print(f"     实际 semantic_fp={digest}")
        print("     请删除该文件后重新运行 python scripts/setup_model.py --onnx 生成。")
    return False


def export_onnx_from_pt(pt_path: str) -> bool:
    """从已校验的 .pt 本地导出 .onnx（复用 export_onnx.py，参数与其默认一致；无网络访问）。"""
    try:
        from export_onnx import export as export_pt
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] 无法导入 export_onnx.py 的导出逻辑: {exc}")
        return False

    print(f"从已校验的 .pt 本地导出 ONNX（无网络访问）: {pt_path} ...")
    try:
        # 参数与 export_onnx.py 默认值、settings.json 的 input_size=640 保持一致
        out_path = export_pt(pt_path, imgsz=640, opset=12)
    except Exception as exc:  # noqa: BLE001 —— 缺依赖/磁盘等异常统一转可读提示
        print(f"[FAIL] 导出失败: {exc}")
        print("       导出需要完整依赖（ultralytics + torch + onnx）。")
        return False
    return bool(out_path) and os.path.exists(out_path)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="获取并校验模型权重（权重文件不随 Skill 分发）")
    p.add_argument("--check", action="store_true", help="仅校验现有文件，不联网获取")
    p.add_argument("--from", dest="from_path", default=None, metavar="PATH",
                   help="从本地已有 .pt 引入权重（复制到 scripts/ 后校验指纹，离线/加速场景）")
    p.add_argument("--onnx", action="store_true",
                   help="操作 .onnx 产物：确保从已校验的 .pt 导出并校验语义指纹")
    args = p.parse_args(argv)

    target_pt = os.path.join(HERE, MODEL_NAME)
    target_onnx = os.path.join(HERE, ONNX_NAME)

    if args.from_path:
        if not import_from(args.from_path, target_pt):
            return 2

    if args.onnx:
        if args.check:
            if not os.path.exists(target_onnx):
                print(f"[FAIL] ONNX 模型文件不存在: {target_onnx}")
                print("       先运行 python scripts/setup_model.py --onnx 生成（需完整依赖）。")
                print(f"       若 {MODEL_NAME} 也缺失：先在线获取或用 --from 引入 .pt，再执行 --onnx。")
                return 2
            return 0 if verify_onnx(target_onnx) else 3
        # 1) 确保 .pt 可用（缺失则获取，指纹校验必须通过）
        if not os.path.exists(target_pt):
            if not fetch(target_pt):
                return 2
        if not verify(target_pt):
            return 3
        # 2) 确保 .onnx 可用（已存在且校验通过则跳过，否则重新导出）
        if os.path.exists(target_onnx):
            if verify_onnx(target_onnx, quiet=True):
                print(f"[OK] ONNX 已存在且语义指纹校验通过，跳过导出: {target_onnx}")
                return 0
            print("现有 ONNX 校验未通过，将重新导出覆盖 ...")
        if not export_onnx_from_pt(target_pt):
            return 2
        return 0 if verify_onnx(target_onnx) else 3

    if not os.path.exists(target_pt):
        if args.check:
            print(f"[FAIL] 模型文件不存在: {target_pt}")
            print("       下一步：")
            print("       1) 运行不带 --check 的本脚本在线获取（需已安装 ultralytics）；")
            print("       2) 或从已有位置引入：python scripts/setup_model.py --from <该文件路径>。")
            return 2
        if not fetch(target_pt):
            return 2
    ok = verify(target_pt)
    if not ok and args.from_path:
        print(f"     注：本次 --from 引入的源文件未被删除，可核对来源: {args.from_path}")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
