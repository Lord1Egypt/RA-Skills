"""Run with the trusted target Python to check actual imports against an expected root."""
import argparse
import importlib
import sys
from pathlib import Path


def check(root, modules):
    root = root.resolve(strict=True)
    paths = {"python": Path(sys.executable)}
    for name in modules:
        module = importlib.import_module(name)
        if not getattr(module, "__file__", None):
            raise ValueError(f"No module file: {name}")
        paths["import " + name] = Path(module.__file__)
    for name, path in paths.items():
        actual = path.resolve(strict=True)
        if not actual.is_relative_to(root):
            raise ValueError(f"External {name}: {actual}")
        print(name, actual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("modules", nargs="+")
    args = parser.parse_args()
    check(args.root, args.modules)
