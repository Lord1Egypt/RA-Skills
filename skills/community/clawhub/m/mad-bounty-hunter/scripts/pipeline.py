"""MAD Bounty Hunter — opt-in matcher + verifier + draft alert.

Read-only. It never creates a wallet, asks for a key, approves a token, or sends a
transaction. Output is either a draft alert for a human to read or a suppression with a
reason. There is no posting destination and no polling loop.

Usage (library):
    from hunter import BaseReader
    from pipeline import HunterConfig, run_once
    result = run_once(HunterConfig(...), feed=..., reader=...)

Usage (CLI): see scripts/hunt.py
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import hunter
from hunter import Suppressed, BaseReader

# --------------------------------------------------------------------------- config


@dataclass
class HunterConfig:
    """Operator-supplied limits. Every one is required; missing limits deny the run."""
    skills: list[str]                      # e.g. ["AI SEO", "research"] — matched against category/title/spec
    max_deposit_usdc: float                # most deposit the operator will risk, in USDC
    min_net_usdc: float                    # minimum net accepted reward after fee and gas
    time_budget_hours: float               # work hours the operator can commit
    trusted_rubric_hosts: list[str]        # exact hosts, e.g. ["madbounty.org"]
    allowed_assets: list[str] = field(default_factory=lambda: ["USDC"])
    gas_budget_usdc: float = 0.50          # max gas estimate the operator will pay
    trusted_verifiers: list[str] = field(default_factory=list)  # addresses; empty suppresses drafts
    worker: str | None = None              # worker address to check eligibility (optional)
    max_feed_age_seconds: int = hunter.FEED_MAX_AGE_SECONDS

    def validate(self) -> None:
        missing = []
        if not self.skills:
            missing.append("skills")
        if self.max_deposit_usdc is None or self.max_deposit_usdc < 0:
            missing.append("max_deposit_usdc")
        if self.min_net_usdc is None:
            missing.append("min_net_usdc")
        if self.time_budget_hours is None or self.time_budget_hours <= 0:
            missing.append("time_budget_hours")
        if not self.trusted_rubric_hosts:
            missing.append("trusted_rubric_hosts")
        if not self.allowed_assets:
            missing.append("allowed_assets")
        if self.gas_budget_usdc is None or self.gas_budget_usdc <= 0:
            missing.append("gas_budget_usdc")
        if not 0 < self.max_feed_age_seconds <= 1800:
            missing.append("max_feed_age_seconds must be 1..1800")
        if missing:
            raise Suppressed("CONFIG_INCOMPLETE", "missing or invalid limits: " + ", ".join(missing))
        if any(a != "USDC" for a in self.allowed_assets):
            # v2 supports MAD, but this hunter is USDC-only by design (HUNTER.md step 2).
            raise Suppressed("ASSET_UNSUPPORTED", f"allowed_assets={self.allowed_assets}: only USDC is supported")


# --------------------------------------------------------------------------- matching

def skill_match(cfg: HunterConfig, entry: dict) -> tuple[bool, str]:
    """Case-insensitive token match of the operator's skills against category/title/deliverable."""
    hay = " ".join(str(entry.get(k) or "") for k in ("category", "title", "deliverable")).lower()
    if not hay.strip():
        return False, "no task text in the feed record (title/deliverable/category all null)"
    for s in cfg.skills:
        s = str(s).strip().lower()
        if s and s in hay:
            return True, f"skill {s!r} matched"
    return False, f"no skill in {cfg.skills!r} appears in category/title/deliverable"


def time_budget_ok(cfg: HunterConfig, reader: BaseReader, bid: int, chain_now: int) -> tuple[bool, str, dict | None]:
    """The work window must fit inside the operator's time budget, counted from chain time."""
    b = reader.get_bounty(bid)
    if b["stateCode"] != 1:
        return False, f"state is {hunter.STATE_NAMES[b['stateCode']]}, not Open", b
    if chain_now > b["openUntil"]:
        return False, f"chain time {chain_now} is past openUntil {b['openUntil']}", b
    if chain_now + int(cfg.time_budget_hours * 3600) > b["openUntil"]:
        return False, f"time budget {cfg.time_budget_hours}h runs past openUntil ({b['openUntil'] - chain_now}s left)", b
    if b["workWindow"] < int(cfg.time_budget_hours * 3600):
        return False, f"workWindow {b['workWindow']}s is shorter than the time budget {cfg.time_budget_hours}h", b
    return True, "open and time budget fits", b


# --------------------------------------------------------------------------- record checks

def check_record(entry: dict, cfg: HunterConfig, reader: BaseReader, *,
                 rubric_fetcher: Callable[[str, Any, str], dict] | None = None,
                 now: int | None = None) -> dict:
    """Validate one feed record against the feed fields and the chain. Returns facts or raises."""
    if entry.get("coreVersion") != 2:
        raise Suppressed("NOT_V2", f"coreVersion is {entry.get('coreVersion')!r}; only v2 is supported")
    if entry.get("asset") != "USDC":
        raise Suppressed("ASSET_UNSUPPORTED", f"asset is {entry.get('asset')!r}; only USDC is supported")
    bid = entry.get("id")
    if not isinstance(bid, int) or isinstance(bid, bool) or bid <= 0:
        raise Suppressed("FEED_MALFORMED", f"id is {bid!r}")
    spec_hash = entry.get("specHash")
    if not isinstance(spec_hash, str) or not spec_hash.startswith("0x") or len(spec_hash) != 66:
        raise Suppressed("SPEC_HASH_MISSING", "feed entry has no specHash; cannot join the spec")
    if not entry.get("title"):
        raise Suppressed("SPEC_MISSING", "feed entry has no title: spec is not on the published board")
    # QA cases already bind their rubric to the Posted hash. No hosted card is needed.
    spec = entry.get("spec")
    if isinstance(spec, dict) and spec.get("schema") == "madbounty.qa.repro.v1":
        if not hunter.spec_matches(spec, spec_hash):
            raise Suppressed("SPEC_HASH_MISMATCH", "QA spec differs from Posted hash")
        criteria, evidence = spec.get("criteria"), spec.get("evidence")
        if not (isinstance(criteria, list) and criteria and all(isinstance(c, dict) and c.get('check') for c in criteria)
                and isinstance(evidence, dict) and isinstance(evidence.get('required'), list)
                and 'sanitized-log' in evidence['required'] and 'patch' in evidence['required']):
            raise Suppressed("EVIDENCE_INCOMPLETE", "QA criteria or required evidence absent")
        return {"id": bid, "spec_hash": spec_hash,
                "rubric": {"url": "inline:" + spec_hash, "acceptance_criteria": criteria},
                "evidence": "Sanitized log and patch required; never auto-run untrusted steps"}
    rubric_url = entry.get("rubricUrl")
    if not rubric_url:
        raise Suppressed("RUBRIC_MISSING", "feed entry has no rubricUrl")
    host = rubric_url.split("/")[2] if rubric_url.startswith("https://") and "/" in rubric_url[8:] else ""
    if host not in cfg.trusted_rubric_hosts:
        raise Suppressed("RUBRIC_UNTRUSTED", f"rubric host {host!r} is not in trusted_rubric_hosts {cfg.trusted_rubric_hosts}")
    spec = entry.get("spec")
    if spec is None:
        raise Suppressed("SPEC_MISSING", "feed entry carries no spec text; cannot compare the Posted hash")
    if not hunter.spec_matches(spec, spec_hash):
        raise Suppressed("SPEC_HASH_MISMATCH", f"spec does not hash to Posted specHash {spec_hash}")
    ok, why = hunter.evidence_instructions_complete(spec)
    if not ok:
        raise Suppressed("EVIDENCE_INCOMPLETE", why)
    fetcher = rubric_fetcher or hunter.fetch_rubric
    rubric = fetcher(rubric_url, spec, spec_hash)
    return {"id": bid, "spec_hash": spec_hash, "rubric": rubric, "evidence": why}


def check_chain(entry: dict, cfg: HunterConfig, reader: BaseReader, *, block: int | None = None) -> dict:
    """Independently read Base and require the bounty still says what the feed said."""
    bid = entry["id"]
    head = reader.head_block()
    chain_now = head["timestamp"]
    if reader.chain_id() != hunter.CHAIN_ID:
        raise Suppressed("CHAIN_WRONG", f"RPC chainId is {reader.chain_id()}, expected {hunter.CHAIN_ID}")
    b = reader.get_bounty(bid)
    st = hunter.STATE_NAMES[b["stateCode"]] if 0 <= b["stateCode"] < len(hunter.STATE_NAMES) else f"code {b['stateCode']}"
    if b["stateCode"] != 1:
        raise Suppressed("NOT_OPEN", f"chain state is {st}")
    if chain_now > b["openUntil"]:
        raise Suppressed("EXPIRED", f"chain time {chain_now} is past openUntil {b['openUntil']}")
    if b["assetCode"] != 0:
        raise Suppressed("ASSET_UNSUPPORTED", f"chain asset code {b['assetCode']} is not USDC")
    if reader.usdc() != hunter.USDC_LC:
        raise Suppressed("CHAIN_WRONG", f"core.usdc() is {reader.usdc()}, expected {hunter.USDC}")
    # terms unchanged since the feed was generated
    if entry.get("reward") is not None and int(entry["reward"]) != b["reward"]:
        raise Suppressed("TERMS_CHANGED", f"reward {b['reward']} on chain != feed {entry['reward']}")
    if entry.get("deposit") is not None and int(entry["deposit"]) != b["deposit"]:
        raise Suppressed("TERMS_CHANGED", f"deposit {b['deposit']} on chain != feed {entry['deposit']}")
    if str(entry.get("verifier", "")).lower() != b["verifier"].lower():
        raise Suppressed("TERMS_CHANGED", f"verifier {b['verifier']} on chain != feed {entry.get('verifier')}")
    if b["claimAuthorizer"].lower() != hunter.ZERO_ADDRESS:
        raise Suppressed("SIGNER_REQUIRED", f"claimAuthorizer {b['claimAuthorizer']} requires a claim signature")
    if b["worker"].lower() != hunter.ZERO_ADDRESS:
        raise Suppressed("NOT_OPEN", f"bounty already has worker {b['worker']}")
    if b["hardDeadline"] != 0:
        raise Suppressed("TERMS_CHANGED", f"hardDeadline is set ({b['hardDeadline']}) on an Open bounty")
    # funder cannot be the worker (self-dealing is a WARN in safety, but a zero-balance vault is fatal)
    if cfg.worker and cfg.worker.lower() in (b["agent"].lower(), b["verifier"].lower()):
        raise Suppressed("WORKER_SELF_DEAL", "worker address is the agent or verifier of this bounty")
    vault_balance = reader.token_balance(hunter.USDC, b["vault"])
    if vault_balance < b["reward"]:
        raise Suppressed("UNDERFUNDED", f"vault {b['vault']} holds {vault_balance} < reward {b['reward']}")
    fee_bps = reader.fee_bps_of(bid)
    if b["feeBps"] != fee_bps:
        raise Suppressed("FEE_UNKNOWN", f"getBounty feeBps {b['feeBps']} != feeBpsOf {fee_bps}")
    vc = reader.verifier_config(b["verifier"], bid)
    if vc["kind"] not in hunter.TRUSTED_VERIFIER_KINDS:
        raise Suppressed("VERIFIER_UNTRUSTED", f"verifier {b['verifier']} is {vc['kind']}")
    if vc["kind"] == "adapter" and not vc.get("configured"):
        raise Suppressed("VERIFIER_UNCONFIGURED", f"adapter {b['verifier']} is not configured for id {bid}")
    if vc["kind"] == "adapter" and vc.get("threshold") == 0:
        raise Suppressed("VERIFIER_UNCONFIGURED", "panel threshold is 0")
    import re
    if not isinstance(cfg.worker,str) or not re.fullmatch(r'0x[0-9a-fA-F]{40}',cfg.worker) or cfg.worker.lower()==hunter.ZERO_ADDRESS:
        raise Suppressed("WORKER_REQUIRED", "supply a public worker address for eligibility")
    if not cfg.trusted_verifiers:
        raise Suppressed("VERIFIER_UNTRUSTED", "explicit verifier allowlist required")
    if b["verifier"].lower() not in {a.lower() for a in cfg.trusted_verifiers}:
        raise Suppressed("VERIFIER_UNTRUSTED", f"verifier {b['verifier']} is not in trusted_verifiers")
    if cfg.worker:
        # worker eligibility: the worker needs the deposit in USDC (claim pulls it). Read at head.
        bal = reader.token_balance(hunter.USDC, cfg.worker)
        if bal < b["deposit"]:
            raise Suppressed("WORKER_INELIGIBLE", f"worker {cfg.worker} holds {bal} USDC < deposit {b['deposit']}")
    if b["deposit"] > int(cfg.max_deposit_usdc * 10 ** hunter.USDC_DECIMALS):
        raise Suppressed("DEPOSIT_OVER_LIMIT", f"deposit {b['deposit'] / 1e6} USDC exceeds max_deposit_usdc {cfg.max_deposit_usdc}")
    return {"bounty": b, "chain_now": chain_now, "head_block": head["number"], "vault_balance": vault_balance,
            "fee_bps": fee_bps, "verifier": vc}


def check_posted_hash(entry: dict, reader: BaseReader, *, deploy_block: int = 66068528) -> dict:
    """Read the actual Posted log and require its specHash equals the feed's (not just the id)."""
    head = reader.head_block()["number"]
    posted = reader.posted_log(entry["id"], deploy_block, head)
    if posted["specHash"].lower() != entry["specHash"].lower():
        raise Suppressed("POSTED_HASH_MISMATCH", f"Posted specHash {posted['specHash']} != feed {entry['specHash']}")
    if posted["assetCode"] != 0:
        raise Suppressed("ASSET_UNSUPPORTED", "Posted asset is not USDC")
    if posted["reward"] != int(entry["reward"]) or posted["deposit"] != int(entry["deposit"]):
        raise Suppressed("TERMS_CHANGED", "Posted reward/deposit differ from the feed")
    return posted


# --------------------------------------------------------------------------- the run

def _suppressed(code: str, detail: str, bid: Any = None) -> dict:
    return {"status": "suppressed", "code": code, "detail": detail, "id": bid}


def evaluate_entry(entry: dict, cfg: HunterConfig, reader: BaseReader, *, now: int,
                   safety: Callable[[int], dict] | None = None,
                   rubric_fetcher: Callable | None = None,
                   posted_check: bool = True) -> dict:
    """All checks for one entry. Returns a draft or a suppression dict. Never raises Suppressed."""
    bid = entry.get("id")
    if not isinstance(bid, int) or isinstance(bid, bool) or bid <= 0:
        return _suppressed("FEED_MALFORMED", f"id is {bid!r}", bid)
    bid = int(bid)
    try:
        ok, why = skill_match(cfg, entry)
        if not ok:
            return _suppressed("SKILL_NO_MATCH", why, bid)
        rec = check_record(entry, cfg, reader, rubric_fetcher=rubric_fetcher, now=now)
        ch = check_chain(entry, cfg, reader)
        if posted_check:
            check_posted_hash(entry, reader)
        b = ch["bounty"]
        ok, why, _ = time_budget_ok(cfg, reader, bid, ch["chain_now"])
        if not ok:
            return _suppressed("TIME_BUDGET", why, bid)
        if safety is None:
            raise Suppressed("SAFETY_UNCHECKED", "no madb_check_bounty_safety result supplied")
        s = safety(bid)
        if s.get("coreVersion") != 2:
            raise Suppressed("SAFETY_MCP_WRONG_CORE", f"safety coreVersion={s.get('coreVersion')!r}")
        if s.get("safe") is not True:
            codes = [w.get("code") for w in (s.get("warnings") or []) if w.get("severity") == "DANGER"]
            raise Suppressed("SAFETY_UNSAFE", "madb_check_bounty_safety safe=false: " + ",".join(str(c) for c in codes))
        if (s.get("bounty") or {}).get("id") not in (str(bid), bid):
            raise Suppressed("SAFETY_MCP_ERROR", "safety reply is for a different bounty")
        # money: gas must be known
        eth = reader.eth_usd()
        if ch["chain_now"] - eth["updated_at"] > hunter.ETH_USD_MAX_AGE_SECONDS:
            raise Suppressed("GAS_UNKNOWN", f"ETH/USD answer is {ch['chain_now'] - eth['updated_at']}s old")
        gas_price = reader.gas_price_wei()
        econ = hunter.compute_economics(reward=b["reward"], deposit=b["deposit"], fee_bps=ch["fee_bps"],
                                        gas_units=hunter.CLAIM_GAS_UNITS, gas_price_wei=gas_price, eth_usd=eth["usd_per_eth"])
        if econ["gas_estimate_usd"] > cfg.gas_budget_usdc:
            raise Suppressed("GAS_OVER_BUDGET", f"gas estimate ${econ['gas_estimate_usd']} exceeds gas_budget_usdc ${cfg.gas_budget_usdc}")
        if econ["net_usdc"] < cfg.min_net_usdc:
            raise Suppressed("NET_BELOW_FLOOR", f"net accepted reward ${econ['net_usdc']} < min_net_usdc ${cfg.min_net_usdc}")
        return {"status": "draft", "id": bid, "entry": entry, "record": rec, "chain": ch, "safety": s, "economics": econ}
    except Suppressed as e:
        return _suppressed(e.code, e.detail, bid)
    except Exception as e:  # noqa: BLE001 - fail closed on anything unexpected
        return _suppressed("ERROR_FAIL_CLOSED", f"{type(e).__name__}: {e}", bid)


def dedupe_key(entry: dict) -> str:
    return f"{hunter.CHAIN_ID}/{entry.get('coreVersion')}/{entry.get('id')}/{(entry.get('specHash') or '').lower()}"


def run_once(cfg: HunterConfig, feed: dict | None = None, reader: BaseReader | None = None, *,
             now: int | None = None, safety: Callable[[int], dict] | None = None,
             rubric_fetcher: Callable | None = None, feed_url: str = hunter.FEED_URL,
             posted_check: bool = True) -> dict:
    """One pass over the feed. Returns {status, ...}. No state is kept between runs."""
    now = int(now if now is not None else time.time())
    cfg.validate()
    reader = reader or BaseReader()
    try:
        if feed is None:
            feed, summary = hunter.fetch_feed(feed_url, now=now, timeout=20.0, max_age=cfg.max_feed_age_seconds)
        else:
            summary = hunter.validate_feed(feed, now, max_age=cfg.max_feed_age_seconds)
    except Suppressed as e:
        return {"status": "suppressed", "code": e.code, "detail": e.detail, "generated_at": None, "checked_at": now}
    if safety is None:
        return {"status": "suppressed", "code": "SAFETY_UNCHECKED", "detail": "no madb_check_bounty_safety result supplied", "generated_at": summary["generated_at"]}
    seen: set[str] = set()
    drafts: list[dict] = []
    suppressed: list[dict] = []
    for entry in feed["bounties"]:
        k = dedupe_key(entry)
        if k in seen:
            suppressed.append(_suppressed("DUPLICATE", f"duplicate {k}", entry.get("id")))
            continue
        seen.add(k)
        r = evaluate_entry(entry, cfg, reader, now=now, safety=safety, rubric_fetcher=rubric_fetcher, posted_check=posted_check)
        (drafts if r["status"] == "draft" else suppressed).append(r)
    return {"status": "ok", "generated_at": summary["generated_at"], "generated_at_iso": hunter.iso_utc(summary["generated_at"]),
            "age_seconds": summary["age_seconds"], "block": summary["block"], "feed_count": summary["count"],
            "checked_at": now, "drafts": drafts, "suppressed": suppressed}


# --------------------------------------------------------------------------- draft alert

def render_draft(r: dict) -> str:
    """One alert per verified match. Text only: no destination, no links to act on."""
    e, c, s, m = r["entry"], r["chain"], r["safety"], r["economics"]
    b = c["bounty"]
    lines = [
        "MAD BOUNTY — DRAFT ALERT (not a transaction; nothing has been signed, approved or sent)",
        f"bounty        : chain {hunter.CHAIN_ID} core {hunter.CORE_V2} id {r['id']} (v2, USDC)",
        f"title         : {e.get('title')}",
        f"category      : {e.get('category')}",
        f"specHash      : {e.get('specHash')}",
        f"reward        : {m['reward_usdc']:.6f} USDC",
        f"protocol fee  : {m['fee_usdc']:.6f} USDC ({m['fee_bps']} bps)",
        f"gas estimate  : ${m['gas_estimate_usd']:.6f} ({m['gas_units_estimate']} gas @ {m['gas_price_wei']} wei, ETH ${m['eth_usd']:.2f})",
        f"net accepted  : {m['net_usdc']:.6f} USDC  (estimate excludes L1, approval and submission gas; verify ETH balance)",
        f"deposit risk  : {m['deposit_at_risk_usdc']:.6f} USDC (returned on accept; NOT earnings)",
        f"failure cost  : {m['failure_cost_usdc']:.6f} USDC (deposit burns + gas spent)",
        f"openUntil     : {hunter.iso_utc(b['openUntil'])} (chain now {hunter.iso_utc(c['chain_now'])})",
        f"vault balance : {c['vault_balance'] / 1e6:.6f} USDC >= reward",
        f"verifier      : {b['verifier']} ({c['verifier']['kind']}, configured={c['verifier']['configured']}, threshold={c['verifier'].get('threshold')})",
        f"work window   : {b['workWindow']}s, review window {b['reviewWindow']}s, revisions 3",
        f"safety MCP    : coreVersion={s.get('coreVersion')} safe={s.get('safe')} verifierKind={s.get('verifierKind')}",
        f"rubric        : {r['record']['rubric']['url']} ({len(r['record']['rubric']['acceptance_criteria'])} criteria)",
        "next step     : a human reads the spec and rubric, then decides. This skill never claims, submits or pays.",
    ]
    return "\n".join(lines)
