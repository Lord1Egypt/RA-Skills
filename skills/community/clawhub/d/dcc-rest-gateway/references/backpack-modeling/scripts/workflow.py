"""Progress, receipts and the shared native sample schedule for batch workers."""

import json
import os
import time
from hashlib import sha256


LANES = ("A", "B", "C")
SAMPLES = 13
EXTENSIONS = {"maya": ".ma", "max": ".max", "blender": ".blend"}
STAGE_COUNTS = {"maya": 24, "max": 24, "blender": 8}


class Cancelled(RuntimeError):
    """A stop was requested for this run."""


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, row):
    text = json.dumps(row, allow_nan=False, ensure_ascii=False, indent=2) + "\n"
    pending = path.with_suffix(path.suffix + ".tmp")
    pending.write_text(text, encoding="utf-8")
    for attempt in range(5):
        try:
            pending.replace(path)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 4:
                raise
            time.sleep(.02)


def scene_path(output, engine):
    return output / ("backpacks" + EXTENSIONS[engine])


def file_hash(path):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def guard(output):
    if (output / "stop").exists():
        raise Cancelled("Stop marker received")


class Journal:
    def __init__(self, output, run, stream):
        self.output = output
        self.run = run
        self.stream = stream
        self.completed = {lane: [] for lane in LANES}
        self.in_flight = []
        self.samples = 0
        self.checkpoint("building")

    def guard(self):
        guard(self.output)

    def event(self, event, **fields):
        row = dict(self.run, event=event, t_ns=time.perf_counter_ns(), **fields)
        self.stream.write(json.dumps(row, allow_nan=False, ensure_ascii=False) + "\n")
        self.stream.flush()

    def checkpoint(self, state):
        write_json(self.output / "checkpoint.json", dict(
            self.run, state=state, completed=self.completed, in_flight=self.in_flight,
            stages=sum(map(len, self.completed.values())), samples=self.samples,
        ))

    def begin_group(self, index):
        self.guard()
        if self.in_flight or any(len(ids) != index for ids in self.completed.values()):
            raise RuntimeError(f"Out-of-order stage group {index}")
        self.in_flight = [f"{lane}-{index}" for lane in LANES]
        self.checkpoint("building")
        self.event("group_begin", index=index, in_flight=self.in_flight)

    def sample(self, lane, index, tick, point, plug, values):
        self.samples += 1
        self.event("sample", lane=lane, index=index, tick=tick, evaluated_world=point,
                   plug=plug, values=values)

    def commit(self, lane, index, evidence):
        item = f"{lane}-{index}"
        if item not in self.in_flight or len(self.completed[lane]) != index:
            raise RuntimeError(f"Out-of-order commit {item}")
        self.event("commit", id=item, lane=lane, index=index, evidence=evidence)
        self.in_flight.remove(item)
        self.completed[lane].append(item)
        self.checkpoint("building")

    def check_complete(self):
        self.guard()
        engine = self.run["engine"]
        per_lane = STAGE_COUNTS[engine]
        expected_samples = per_lane * len(LANES) * SAMPLES if engine != "blender" else 0
        if (self.in_flight or any(len(ids) != per_lane for ids in self.completed.values())
                or self.samples != expected_samples):
            raise RuntimeError("Incomplete stage or sample count")


def sample_model(journal, stages, begin):
    """Interleave the exact native recipe operations in each three-lane group."""
    expected = STAGE_COUNTS[journal.run["engine"]]
    if tuple(stages) != LANES or any(len(labels) != expected for labels in stages.values()):
        raise RuntimeError("Unexpected native stage plan")
    for index in range(expected):
        journal.begin_group(index)
        operations = {}
        for lane in LANES:
            journal.guard()
            operations[lane] = begin(lane, index)
        initial, final, changed = {}, {}, {lane: False for lane in LANES}
        for tick in range(SAMPLES):
            for lane, operation in operations.items():
                journal.guard()
                point = operation.sample(t=tick / (SAMPLES - 1)) if tick else operation.point()
                values = operation.values
                if tick == 0:
                    initial[lane] = values
                elif tick < SAMPLES - 1:
                    changed[lane] |= values != initial[lane]
                final[lane] = values
                journal.sample(lane, index, tick, point, operation.plug, values)
        for lane, operation in operations.items():
            journal.guard()
            receipt = operation.finish()
            if (not changed[lane] or final[lane] == initial[lane] or receipt["progress"] != 1
                    or receipt["values"] != final[lane]
                    or receipt["after"]["faces"] <= receipt["before"]["faces"]):
                raise RuntimeError(f"Native readback did not confirm stage {lane}-{index}")
            journal.commit(lane, index, receipt)
