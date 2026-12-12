"""Coordinate finite, application-verified plans on the caller's bound task."""

from contextlib import contextmanager, suppress
from copy import deepcopy
from dataclasses import asdict, dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp
from typing import Dict, Optional, Tuple


@dataclass(frozen=True)
class Binding:
    process_id: int
    window_handle: int
    document_id: str


@dataclass(frozen=True)
class Action:
    id: str
    lane: str
    payload: dict


@dataclass(frozen=True)
class Batch:
    id: str
    actions: Tuple[Action, ...]


@dataclass(frozen=True)
class Plan:
    id: str
    binding: Binding
    lanes: Tuple[str, ...]
    batches: Tuple[Batch, ...]


@dataclass(frozen=True)
class Proof:
    status: str
    evidence: Optional[dict] = None


@dataclass(frozen=True)
class Readback:
    binding: Binding
    proofs: Dict[str, Proof]
    state: Optional[dict] = None


class CheckpointError(RuntimeError):
    """The checkpoint or the application's readback could not be trusted."""


class CheckpointBusy(CheckpointError):
    """Another coordinator is holding the checkpoint lock."""


class CheckpointBlocked(CheckpointError):
    """The plan cannot proceed with the current application evidence."""


_VERSION = 1
_PROOF_STATES = ("applied", "not_applied", "unknown", "in_flight")
_ENTRY_STATES = ("verified", "not_applied", "unknown", "in_flight")


def _identifier(value):
    return isinstance(value, str) and bool(value.strip())


def _binding_valid(binding):
    return (type(binding) is Binding and _identifier(binding.document_id)
            and type(binding.process_id) is int and binding.process_id > 0
            and type(binding.window_handle) is int and binding.window_handle > 0)


def _validate_json(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError("JSON object keys must be strings")
            _validate_json(child)
    elif isinstance(value, list):
        for child in value:
            _validate_json(child)
    elif value is not None and not isinstance(value, (bool, int, float, str)):
        raise ValueError("expected JSON-compatible values")


def _plan_header(plan):
    if not isinstance(plan, Plan) or not _identifier(plan.id) or not _binding_valid(plan.binding):
        raise ValueError("expected a plan ID and an exact target/document binding")
    if (not isinstance(plan.lanes, (tuple, list)) or not plan.lanes
            or not all(map(_identifier, plan.lanes)) or len(set(plan.lanes)) != len(plan.lanes)):
        raise ValueError("expected distinct named lanes")
    if not isinstance(plan.batches, (tuple, list)) or not plan.batches:
        raise ValueError("expected a finite, non-empty sequence of batches")

    batch_ids = set()
    action_ids = set()
    for batch in plan.batches:
        if not isinstance(batch, Batch) or not _identifier(batch.id) or batch.id in batch_ids:
            raise ValueError("expected distinct batch IDs")
        batch_ids.add(batch.id)
        if not isinstance(batch.actions, (tuple, list)) or not batch.actions:
            raise ValueError(f"expected actions in batch {batch.id!r}")
        for action in batch.actions:
            if not isinstance(action, Action) or not _identifier(action.id) or action.id in action_ids:
                raise ValueError("expected distinct stable action IDs")
            action_ids.add(action.id)
            if action.lane not in plan.lanes or not isinstance(action.payload, dict):
                raise ValueError(f"expected a declared lane and JSON payload for {action.id!r}")
            _validate_json(action.payload)

    declaration = {"version": _VERSION, "plan": asdict(plan)}
    encoded = json.dumps(declaration, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {"version": _VERSION, "plan_id": plan.id, "binding": asdict(plan.binding),
            "plan_digest": hashlib.sha256(encoded.encode("utf-8")).hexdigest()}


@contextmanager
def _exclusive_lock(path):
    # The sidecar keeps the same file identity across journal replacements. The
    # OS releases its lock on close or process exit, including forced termination.
    with path.with_name(path.name + ".lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise CheckpointBusy(f"checkpoint already locked: {path}") from error
            raise
        yield


def _sync_directory(path):
    directory = os.open(path, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _durable_replace(source, destination, *, replace_existing=True):
    if os.name == "nt":
        # MoveFileExW is also used for os.replace. Request write-through on the
        # same volume and omit COPY_ALLOWED so there is no copy/delete fallback.
        import ctypes
        from ctypes import wintypes

        replace = ctypes.WinDLL("kernel32", use_last_error=True).MoveFileExW
        replace.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD)
        replace.restype = wintypes.BOOL
        write_through = 0x8
        if not replace(str(source), str(destination), int(replace_existing) | write_through):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.replace(source, destination)
        _sync_directory(destination.parent)


def _create_checkpoint_directory(path):
    if path.is_dir():
        # A completed program.json proves the directory entry survived its
        # creation sync. Recovery from an interrupted mkdir still needs one.
        if os.name != "nt" and not (path / "program.json").is_file():
            _sync_directory(path.parent)
        return
    if path == path.parent:
        raise FileNotFoundError(f"checkpoint filesystem root is unavailable: {path}")
    _create_checkpoint_directory(path.parent)
    if os.name == "nt":
        temporary = Path(mkdtemp(prefix=".checkpoint-dir-", dir=path.parent))
        try:
            _durable_replace(temporary, path, replace_existing=False)
        except OSError:
            if not path.is_dir():
                raise
        finally:
            with suppress(FileNotFoundError):
                temporary.rmdir()
    else:
        path.mkdir(exist_ok=True)
        _sync_directory(path.parent)


def _save(path, journal):
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                prefix=f".{path.name}.", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(journal, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        _durable_replace(temporary, path)
    finally:
        if temporary is not None:
            with suppress(FileNotFoundError):
                temporary.unlink()


def _evidence_valid(evidence, required):
    if not isinstance(evidence, dict) or (required and not evidence):
        return False
    try:
        _validate_json(evidence)
        json.dumps(evidence, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return False
    return True


def _state_matches(expected, observed):
    return (_evidence_valid(expected, required=False)
            and _evidence_valid(observed.state, required=False)
            and json.dumps(expected, sort_keys=True)
            == json.dumps(observed.state, sort_keys=True))


def _load(path, header, plan):
    try:
        journal = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return dict(header, entries={})
    except (ValueError, RecursionError) as error:
        raise CheckpointError("invalid checkpoint JSON") from error

    if not isinstance(journal, dict) or journal.keys() != header.keys() | {"entries"}:
        raise CheckpointError("invalid checkpoint structure")
    actual_header = {key: journal[key] for key in header}
    if json.dumps(actual_header, sort_keys=True) != json.dumps(header, sort_keys=True):
        raise CheckpointError("checkpoint belongs to a different plan, target or document, or uses another version")

    entries = journal["entries"]
    action_ids = {action.id for batch in plan.batches for action in batch.actions}
    if not isinstance(entries, dict) or entries.keys() - action_ids:
        raise CheckpointError("checkpoint contains invalid action IDs")
    for action_id, entry in entries.items():
        if (not isinstance(entry, dict) or entry.keys() != {"status", "evidence"}
                or entry["status"] not in _ENTRY_STATES
                or not _evidence_valid(entry["evidence"], entry["status"] in ("verified", "not_applied"))):
            raise CheckpointError(f"invalid checkpoint entry for {action_id!r}")

    # An attempt always journals the entire batch before its first dispatch.
    # Only the last entered batch may still have unverified actions.
    incomplete = False
    for batch in plan.batches:
        present = [entries[action.id] for action in batch.actions if action.id in entries]
        if present and (incomplete or len(present) != len(batch.actions)):
            raise CheckpointError(f"inconsistent checkpoint history at batch {batch.id!r}")
        incomplete = not present or any(row["status"] != "verified" for row in present)
    return journal


def _proofs(report, binding, actions):
    if not isinstance(report, Readback) or not _binding_valid(report.binding) or report.binding != binding:
        raise CheckpointBlocked("readback target or document changed")
    if not isinstance(report.proofs, dict) or report.proofs.keys() != {action.id for action in actions}:
        raise CheckpointBlocked("readback must account for each requested action ID")
    for action_id, proof in report.proofs.items():
        if not isinstance(proof, Proof) or proof.status not in _PROOF_STATES:
            raise CheckpointBlocked(f"invalid app readback for {action_id!r}")
        if proof.evidence is None and proof.status in ("unknown", "in_flight"):
            continue
        if not _evidence_valid(proof.evidence, proof.status in ("applied", "not_applied")):
            raise CheckpointBlocked(f"invalid app evidence for {action_id!r}")
    return report.proofs


def _record(path, journal, actions, proofs):
    for action in actions:
        proof = proofs[action.id]
        status = "verified" if proof.status == "applied" else proof.status
        journal["entries"][action.id] = {"status": status, "evidence": deepcopy(proof.evidence) or {}}
    _save(path, journal)


def _check_retry_order(batch, pending):
    pending_ids = {action.id for action in pending}
    pending_lanes = set()
    for action in batch.actions:
        if action.id in pending_ids:
            pending_lanes.add(action.lane)
        elif action.lane in pending_lanes:
            raise CheckpointBlocked(f"retry would reorder lane {action.lane!r} at {action.id!r}")


def _require_applied(actions, proofs):
    for action in actions:
        if proofs[action.id].status != "applied":
            raise CheckpointBlocked(f"verified history cannot be confirmed for {action.id!r}")


def run_plan(plan: Plan, checkpoint_path, *, dispatch, readback) -> dict:
    """Return the completed journal or raise at the first blocked batch.

    dispatch(binding, batch_id, actions) makes one guarded attempt for the
    supplied ordered tuple and returns app Readback. readback(binding, actions)
    does a fresh, read-only check of the named IDs, including verified history.
    For a new journal it receives an empty tuple and still attests the binding.
    After any dispatch, a final readback must confirm all plan IDs together.
    Both callbacks return the observed binding and evidence for every given ID.
    Callback exceptions stop the run and propagate unchanged.
    """
    plan = deepcopy(plan)
    header = _plan_header(plan)
    path = Path(checkpoint_path).resolve()
    if path.name.rstrip(" .").casefold().endswith(".lock"):
        raise ValueError("checkpoint paths ending in .lock are reserved for coordinator locks")
    binding = plan.binding
    actions = tuple(action for batch in plan.batches for action in batch.actions)

    with _exclusive_lock(path):
        journal = _load(path, header, plan)
        entries = journal["entries"]
        remembered = tuple(action for action in actions if action.id in entries)
        proofs = _proofs(readback(binding, deepcopy(remembered)), binding, remembered)
        _require_applied((action for action in remembered if entries[action.id]["status"] == "verified"), proofs)
        unverified = [action for action in remembered if entries[action.id]["status"] != "verified"]
        if unverified:
            _record(path, journal, unverified, proofs)

        dispatched = False
        for batch in plan.batches:
            pending = tuple(action for action in batch.actions
                            if entries.get(action.id, {}).get("status") != "verified")
            if not pending:
                continue
            blocked = [action.id for action in pending
                       if action.id in entries and entries[action.id]["status"] != "not_applied"]
            if blocked:
                raise CheckpointBlocked(f"unresolved app effects in batch {batch.id!r}: {blocked!r}")
            _check_retry_order(batch, pending)
            for action in pending:
                entries[action.id] = {"status": "in_flight", "evidence": {}}
            _save(path, journal)

            report = dispatch(binding, batch.id, deepcopy(pending))
            dispatched = True
            proofs = _proofs(report, binding, pending)
            _record(path, journal, pending, proofs)
            incomplete = [action.id for action in pending if entries[action.id]["status"] != "verified"]
            if incomplete:
                raise CheckpointBlocked(f"batch {batch.id!r} did not verify: {incomplete!r}")

        if dispatched:
            final_proofs = _proofs(readback(binding, deepcopy(actions)), binding, actions)
            _require_applied(actions, final_proofs)
        return journal


@dataclass(frozen=True)
class AskPlanner:
    """Stop at a verified boundary where the next input needs a decision."""
    reason: str


def _decode_batch(row):
    if not isinstance(row, dict) or set(row) != {"id", "actions"} or not isinstance(row["actions"], list):
        raise CheckpointError("invalid stored program batch")
    if any(not isinstance(item, dict) or set(item) != {"id", "lane", "payload"} for item in row["actions"]):
        raise CheckpointError("invalid stored program action")
    return Batch(row["id"], tuple(Action(**item) for item in row["actions"]))


def _run_program_batch(plan, history, path, decision_state, state_after, dispatch, readback):
    actions = history + tuple(plan.batches[0].actions)

    def inspect():
        observed = readback(plan.binding, deepcopy(actions))
        proofs = _proofs(observed, plan.binding, actions)
        _require_applied(history, proofs)
        return observed

    batch = plan.batches[0]
    with _exclusive_lock(path):
        journal = _load(path, _plan_header(plan), plan)
        observed = inspect()
        entries = journal["entries"]
        proofs = {action.id: observed.proofs[action.id] for action in batch.actions}
        _require_applied((action for action in batch.actions
                          if entries.get(action.id, {}).get("status") == "verified"), proofs)
        if any(proof.status in ("unknown", "in_flight") for proof in proofs.values()):
            raise CheckpointBlocked("pending program action requires reconciliation")
        pending = tuple(action for action in batch.actions if proofs[action.id].status == "not_applied")
        _check_retry_order(batch, pending)
        if pending:
            expected = deepcopy(decision_state)
            applied = tuple(action for action in batch.actions if proofs[action.id].status == "applied")
            if applied and state_after is not None:
                expected = state_after(expected, deepcopy(applied))
            if not _state_matches(expected, observed):
                raise CheckpointBlocked("application state no longer matches the frozen decision")
            # Applied proofs and pending dispatch markers share one durable
            # write. A crash between separate writes would leave a partial
            # batch that resume cannot reconcile.
            for action in applied:
                entries[action.id] = {
                    "status": "verified",
                    "evidence": deepcopy(proofs[action.id].evidence) or {},
                }
            for action in pending:
                entries[action.id] = {"status": "in_flight", "evidence": {}}
            _save(path, journal)
            saved = readback(plan.binding, deepcopy(actions))
            saved_proofs = _proofs(saved, plan.binding, actions)
            _require_applied(history, saved_proofs)
            if any(saved_proofs[action.id].status in ("unknown", "in_flight")
                   for action in batch.actions):
                raise CheckpointBlocked("pending program action requires reconciliation")
            saved_pending = tuple(action for action in batch.actions
                                  if saved_proofs[action.id].status == "not_applied")
            if saved_pending != pending:
                raise CheckpointBlocked("pending actions changed after journaling")
            if not _state_matches(expected, saved):
                raise CheckpointBlocked("application state changed after journaling")
            receipt = dispatch(plan.binding, batch.id, deepcopy(pending))
            delivered = _proofs(receipt, plan.binding, pending)
            # Preserve application-confirmed deliveries across a failed final read.
            # Actions omitted from dispatch still need fresh whole-batch evidence.
            _record(path, journal, pending, delivered)
            observed = inspect()
            proofs = dict(observed.proofs)
            _require_applied((action for action in batch.actions
                              if entries[action.id]["status"] == "verified"), proofs)
            for action in pending:
                delivery = delivered[action.id]
                if delivery.status in ("unknown", "in_flight") and proofs[action.id].status != "applied":
                    proofs[action.id] = delivery
        _record(path, journal, batch.actions, proofs)
        _require_applied(batch.actions, proofs)
        return observed


def run_program(program_id, binding, lanes, directory, *, decide, dispatch, readback,
                state_after=None, max_batches=64):
    """Execute generated batches until decide returns None or AskPlanner.

    readback(binding, actions) returns Readback with current application facts
    in state. decide(state, completed_batch_ids) returns one Batch at a time.
    A generated batch is persisted before dispatch and reconciled before any
    new decision on resume. Dispatch uses the caller's existing guarded task.
    state_after(decision_state, applied_actions) may project only the changes
    explained by verified actions. Retry order is enforced per lane. With no
    projection the facts must match.
    Give each independent document its own program directory.
    """
    if (not _identifier(program_id) or not _binding_valid(binding)
            or not isinstance(lanes, (tuple, list)) or not lanes
            or not all(map(_identifier, lanes)) or len(set(lanes)) != len(lanes)):
        raise ValueError("expected a program ID, exact binding and distinct named lanes")
    lanes = tuple(lanes)
    if type(max_batches) is not int or not 1 <= max_batches <= 64:
        raise ValueError("max_batches must be between 1 and 64")
    root = Path(directory).resolve()
    _create_checkpoint_directory(root)
    path = root / "program.json"
    header = dict(version=2, program_id=program_id, binding=asdict(binding), lanes=list(lanes))
    with _exclusive_lock(path):
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            if any(root.glob("batch-*.json")):
                raise CheckpointError("program declaration missing for existing batch checkpoints")
            stored = dict(header, cursor=0, batches=[])
            _save(path, stored)
        except (ValueError, RecursionError) as error:
            raise CheckpointError("invalid program JSON") from error
        if (not isinstance(stored, dict) or set(stored) != set(header) | {"cursor", "batches"}
                or any(json.dumps(stored[k], sort_keys=True) != json.dumps(v, sort_keys=True)
                       for k, v in header.items())):
            raise CheckpointError("program checkpoint belongs to a different declaration")
        cursor, rows = stored["cursor"], stored["batches"]
        if (type(cursor) is not int or cursor < 0 or not isinstance(rows, list)
                or len(rows) not in (cursor, cursor + 1) or len(rows) > max_batches):
            raise CheckpointError("invalid program cursor or batch budget")
        if any(not isinstance(row, dict) or set(row) != {"batch", "decision_state"}
               or not _evidence_valid(row["decision_state"], required=False) for row in rows):
            raise CheckpointError("program checkpoint is missing the frozen decision facts")
        batches = [_decode_batch(row["batch"]) for row in rows]
        expected_paths = {root / f"batch-{number:04d}.json" for number in range(len(batches))}
        if set(root.glob("batch-*.json")) - expected_paths:
            raise CheckpointError("batch checkpoint missing from program declaration")
        if any(len(batch.actions) > 64 for batch in batches):
            raise CheckpointError("stored program batch exceeds 64 actions")
        if batches:
            try:
                _plan_header(Plan(program_id, binding, lanes, tuple(batches)))
            except (TypeError, ValueError, RecursionError) as error:
                raise CheckpointError("invalid stored program declaration") from error
        for number, batch in enumerate(batches[:cursor]):
            single = Plan(program_id, binding, lanes, (batch,))
            previous = _load(root / f"batch-{number:04d}.json", _plan_header(single), single)
            if any(previous["entries"].get(action.id, {}).get("status") != "verified" for action in batch.actions):
                raise CheckpointError("completed program batch has no verified checkpoint")

        history = tuple(action for batch in batches[:cursor] for action in batch.actions)
        observed = None
        while True:
            if cursor == len(batches):
                if observed is None:
                    observed = readback(binding, deepcopy(history))
                    _require_applied(history, _proofs(observed, binding, history))
                if not _evidence_valid(observed.state, required=False):
                    raise CheckpointBlocked("program decisions require current application facts")
                ids = tuple(batch.id for batch in batches)
                decision_state = deepcopy(observed.state)
                choice = decide(deepcopy(decision_state), ids)
                if choice is None or isinstance(choice, AskPlanner):
                    result = dict(status="completed", completed_batches=list(ids))
                    if isinstance(choice, AskPlanner):
                        if not _identifier(choice.reason):
                            raise ValueError("a decision request requires a reason")
                        result.update(status="decision_required", reason=choice.reason, state=decision_state)
                    return result
                if cursor == max_batches:
                    raise CheckpointBlocked("program reached its declared batch budget")
                if (not isinstance(choice, Batch) or not isinstance(choice.actions, (tuple, list))
                        or not 1 <= len(choice.actions) <= 64):
                    raise ValueError("a decision must return a batch of 1–64 actions")
                choice = deepcopy(choice)
                _plan_header(Plan(program_id, binding, lanes, (*batches, choice)))
                batches.append(choice)
                stored["batches"].append({"batch": asdict(choice), "decision_state": decision_state})
                _save(path, stored)

            active = Plan(program_id, binding, lanes, (batches[cursor],))
            observed = _run_program_batch(active, history, root / f"batch-{cursor:04d}.json",
                                          rows[cursor]["decision_state"], state_after, dispatch, readback)
            history += tuple(batches[cursor].actions)
            cursor += 1
            stored["cursor"] = cursor
            _save(path, stored)
