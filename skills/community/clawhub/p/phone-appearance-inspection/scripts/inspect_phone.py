import sys

from skills.phone_vision_runtime.scripts.runner import main


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("phone-appearance-inspection", lambda: sys.exit(main('appearance'))))
