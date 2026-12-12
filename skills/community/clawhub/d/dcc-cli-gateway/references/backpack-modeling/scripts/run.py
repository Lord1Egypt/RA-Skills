"""Build and independently reopen three editable backpacks in a native DCC batch process."""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.dont_write_bytecode = True

from workflow import Cancelled, EXTENSIONS, LANES, SAMPLES, STAGE_COUNTS, file_hash, guard, read_json, scene_path, write_json


HERE = Path(__file__).resolve().parent
WORKER = HERE / "worker.py"


def _windows_taskkill():
    import ctypes

    path = ctypes.create_unicode_buffer(32768)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    length = kernel.GetSystemDirectoryW(path, len(path))
    if not 0 < length < len(path):
        raise OSError("Cannot resolve the Windows system directory")
    return Path(path.value) / "taskkill.exe"


def _stop_process(process, output):
    if process.poll() is not None:
        return
    (output / "stop").touch()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            # Only the batch process tree created by this runner is targeted.
            try:
                subprocess.run([_windows_taskkill(), "/PID", str(process.pid), "/T", "/F"],
                               capture_output=True, timeout=10, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass  # The direct child still gets killed and reaped below.
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if process.poll() is None:
            process.kill()
        process.wait(timeout=10)


def _launch(executable, output, run, action, deadline):
    engine = run["engine"]
    guard(output)
    if time.monotonic() >= deadline:
        raise TimeoutError(f"Batch timeout before {action}")
    host = output / f"{action}-host"
    host.mkdir()
    env = dict(os.environ, DCC_BACKPACK_OUTPUT=str(output), DCC_BACKPACK_ACTION=action,
               DCC_BACKPACK_RUN_ID=run["run_id"], PYTHONDONTWRITEBYTECODE="1")
    if engine == "maya":
        profile = host / "prefs"
        profile.mkdir()
        env.update(MAYA_APP_DIR=str(profile), MAYA_SKIP_USERSETUP_PY="1", MAYA_DISABLE_OPENCL="1")
        command = [executable, "-B", "-u", WORKER]
    elif engine == "max":
        profile, project = host / "prefs", host / "project"
        profile.mkdir()
        project.mkdir()
        env.update(ADSK_3DSMAX_APPDATA_DIR=str(profile), ADSK_3DSMAX_PROJECT_FOLDER_DIR=str(project))
        command = [executable, WORKER, "-listenerlog", host / "listener.log", "-log", host / "max.log"]
    else:
        env["BLENDER_USER_RESOURCES"] = str(host)
        command = [executable, "--background", "--factory-startup", "--disable-autoexec",
                   "--python-exit-code", "1", "--python", WORKER]
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    with (host / "console.log").open("wb") as log:
        process = subprocess.Popen(command, cwd=host, env=env, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT, **flags)
        try:
            while process.poll() is None:
                guard(output)
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"{action} exceeded the batch timeout")
                time.sleep(.1)
        finally:
            try:
                _stop_process(process, output)
            finally:
                write_json(host / "exit.json", {"action": action, "exit_code": process.poll()})
    guard(output)
    report_path = output / f"{action}.json"
    if not report_path.is_file():
        raise RuntimeError(f"{action} exited with code {process.returncode} without a receipt. See {host / 'console.log'}")
    report = read_json(report_path)
    if any(report.get(key) != value for key, value in run.items()) or report.get("action") != action:
        raise RuntimeError(f"{action} returned a receipt for a different run")
    if report["status"] == "cancelled":
        raise Cancelled(f"{action} was cancelled")
    if report["status"] != "complete" or process.returncode:
        raise RuntimeError(f"{action} failed with host exit code {process.returncode}. "
                           f"See {report_path} and {host / 'console.log'}")
    return dict(report, host_exit_code=process.returncode)


def run(engine, executable, output, timeout=600):
    executable = shutil.which(os.fspath(executable))
    if executable is None:
        raise FileNotFoundError("DCC batch executable was not found")
    if Path(executable).stem.lower() in {"maya", "3dsmax"}:
        raise ValueError("Use mayapy or 3dsmaxbatch for Autodesk recipes")
    if engine == "max" and os.name != "nt":
        raise RuntimeError("The 3ds Max batch adapter requires Windows")
    if timeout <= 0:
        raise ValueError("Timeout must be positive")
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    manifest = dict(schema=1, run_id=uuid.uuid4().hex, engine=engine)
    write_json(output / "run.json", manifest)
    deadline = time.monotonic() + timeout
    try:
        built = _launch(Path(executable).resolve(), output, manifest, "build", deadline)
        reopened = _launch(Path(executable).resolve(), output, manifest, "reopen", deadline)
        scene = scene_path(output, engine)
        checkpoint = read_json(output / "checkpoint.json")
        stages = STAGE_COUNTS[engine]
        samples = stages * len(LANES) * SAMPLES if engine != "blender" else 0
        expected = {lane: [f"{lane}-{index}" for index in range(stages)] for lane in LANES}
        if (checkpoint["state"] != "saved" or checkpoint["completed"] != expected
                or checkpoint["in_flight"] or checkpoint["stages"] != stages * len(LANES)
                or checkpoint["samples"] != samples):
            raise RuntimeError("Saved checkpoint is incomplete")
        if built["geometry"] != reopened["geometry"] or not (
            built["scene_sha256"] == reopened["scene_sha256"] == file_hash(scene)
        ):
            raise RuntimeError("The reopened geometry or file differs from the build receipt")
        guard(output)
        result = dict(status="complete", scene=scene.name, scene_sha256=reopened["scene_sha256"],
                      stages=checkpoint["stages"], samples=samples, verification="reopen.json",
                      host_exit_codes={job["action"]: job["host_exit_code"] for job in (built, reopened)})
    except (Cancelled, KeyboardInterrupt) as exc:
        result = dict(status="cancelled", error=str(exc) or "Interrupted")
    except Exception as exc:
        result = dict(status="error", error=str(exc))
    result.update(manifest)
    write_json(output / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=EXTENSIONS)
    parser.add_argument("--executable", required=True, help="Path to mayapy, 3dsmaxbatch, or blender")
    parser.add_argument("--output", type=Path, required=True, help="New output directory in an existing parent")
    parser.add_argument("--timeout", type=int, default=600, help="Seconds for both batch phases (default 600)")
    args = parser.parse_args()
    try:
        result = run(args.engine, args.executable, args.output, args.timeout)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"error: {exc}\n")
    print(json.dumps(result, indent=2))
    return {"complete": 0, "cancelled": 130, "error": 1}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
