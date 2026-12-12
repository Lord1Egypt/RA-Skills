"""Review an explicitly approved MP4 using the signed OpenAPI service."""

from skills.smyx_analysis.scripts.private_video import main


if __name__ == "__main__":
    raise SystemExit(main(scene="DIET_ANALYSIS", review_note="餐品不清晰时换角度复核，份量和配料用称量及配料记录核对。"))
