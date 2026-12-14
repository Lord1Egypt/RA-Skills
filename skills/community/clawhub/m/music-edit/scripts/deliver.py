"""Copy finished WAV and MP3 files into a fresh listening folder."""

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path


def safe_name(label):
    if (
        not label
        or label.startswith(".")
        or any(c in label for c in "/:\\")
        or any(ord(c) < 32 for c in label)
    ):
        raise ValueError(f"Unsupported Finder name {label!r}")
    return label


def deliver(folder, builds):
    out = Path(folder).absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        stage = Path(stage)
        for build in builds:
            report = json.loads((build / "report.json").read_text())
            recipe = json.loads((build / "recipe.json").read_text())
            title = safe_name(
                " - ".join(filter(None, [recipe.get("artist"), report["title"]]))
            )
            for ext in (".wav", ".mp3"):
                dest = stage / (title + ext)
                with (
                    (build / (build.name + ext)).open("rb") as src,
                    dest.open("xb") as f,
                ):
                    shutil.copyfileobj(src, f)
        if out.exists() or out.is_symlink():
            raise FileExistsError(out)
        os.rename(stage, out)
    print(out)
    for path in sorted(out.iterdir()):
        print(path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("builds", type=Path, nargs="+")
    opts = parser.parse_args()
    try:
        deliver(opts.folder, opts.builds)
    except (OSError, ValueError, KeyError) as err:
        parser.error(str(err))
