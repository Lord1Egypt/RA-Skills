"""Check whether this machine can edit and export locally."""

import importlib
import shutil
import subprocess
import sys


def main():
    errors = []
    print("Python", sys.version.split()[0])
    if sys.version_info < (3, 10):
        errors.append("Use Python 3.10 or later")
    for package in ["numpy", "scipy", "soundfile"]:
        try:
            print(package, importlib.import_module(package).__version__)
        except (ImportError, OSError) as exc:
            errors.append(f"{package} unavailable ({exc}). Install requirements.txt")
    if not shutil.which("ffmpeg"):
        errors.append("Install FFmpeg and add it to PATH")
    else:
        for option, names in [
            ("-filters", ["ebur128", "rubberband"]),
            ("-encoders", ["libmp3lame"]),
        ]:
            proc = subprocess.run(
                ["ffmpeg", "-hide_banner", option],
                capture_output=True,
                text=True,
                check=True,
            )
            for name in names:
                if name in proc.stdout.split():
                    print("Found", name)
                else:
                    errors.append("FFmpeg lacks " + name)
    if errors:
        sys.exit("\n".join(errors))
    print(
        "Core dependencies ready. Run scripts/music selftest to check the signal path."
    )


if __name__ == "__main__":
    main()
