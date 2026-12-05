"""_bootstrap.py — 让入口脚本在两种分发形态下都能导入 novel_atlas。

仓库里 novel_atlas 是普通的包目录；平台上传包受「两级目录」限制，
会把包里的模块平铺成 scripts 下的扁平文件：

    novel_atlas/__init__.py        → na_pkg_root.py   （包，带 __path__）
    novel_atlas/merge/__init__.py  → na_pkg_merge.py  （包，带 __path__）
    novel_atlas/merge/places.py    → na_merge_places.py（普通模块）

包必须和普通模块区分开：只有包才允许被继续下钻，也只有包才带 __path__。
如果把普通模块标成包，它内部 `from .x import y` 的相对基准会下移一层，
导入到错误的名字（publish.py 曾因此把 build_anomalies 变成空模块）。

仓库场景没有 na_ 文件，本模块不改变任何导入行为。
"""

import importlib.abc
import importlib.util
import sys
from pathlib import Path


class _FlatFinder(importlib.abc.MetaPathFinder):
    """把 novel_atlas.* 映射到同目录的 na_*.py / na_pkg_*.py。"""

    def find_spec(self, fullname, path=None, target=None):
        if fullname != "novel_atlas" and not fullname.startswith("novel_atlas."):
            return None
        base = Path(__file__).resolve().parent
        rel = fullname[len("novel_atlas"):].strip(".")
        dotted = "root" if not rel else rel.replace(".", "_")
        flat = base / f"na_{dotted}.py"
        if flat.exists():
            return importlib.util.spec_from_file_location(fullname, flat)
        pkg = base / f"na_pkg_{dotted}.py"
        if pkg.exists():
            return importlib.util.spec_from_file_location(
                fullname, pkg, submodule_search_locations=[])
        # 映射不到就交给默认机制报错；不能伪造空包，否则拼写错误会静默变成空模块
        return None


def _install() -> None:
    base = Path(__file__).resolve().parent
    if not (base / "na_pkg_root.py").exists():
        return  # 仓库形态：用真实包
    if any(isinstance(f, _FlatFinder) for f in sys.meta_path):
        return
    try:
        if importlib.util.find_spec("novel_atlas") is not None:
            return  # 已有可导入的包（例如显式指定了项目根）
    except (ImportError, ValueError):
        pass
    sys.meta_path.insert(0, _FlatFinder())


_install()
