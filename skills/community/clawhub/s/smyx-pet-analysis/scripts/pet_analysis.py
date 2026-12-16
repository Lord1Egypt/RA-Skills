"""Analyze one explicitly approved MP4 using the signed OpenAPI service."""

import sys

from skills.smyx_analysis.scripts.private_video import main


if __name__ == "__main__":
    raise SystemExit(main([*sys.argv[1:], "--scene", "PET_ANALYSIS"]))
