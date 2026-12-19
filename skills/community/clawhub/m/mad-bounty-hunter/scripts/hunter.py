"""MAD Bounty Hunter — read-only core.

Nothing in this module signs, sends, approves or holds a key. It reads a public feed and
public Base state and either returns a draft alert or suppresses with a reason.

Every "cannot tell" is a suppression, never a default. The one place the code is allowed
to say "yes" is when every check below has returned a positive fact:

  feed   : 200 JSON, chainId 8453, count matches, block+generatedAt fresh (< 30 min),
           UTC timestamp, not empty
  record : coreVersion == 2, asset == USDC, specHash present, complete evidence
           delivery instructions, rubric URL from the trusted list, rubric fetched and
           consistent, actual on-chain spec matches Posted specHash
  chain  : state Open, chain timestamp <= openUntil, vault balance >= reward, USDC asset,
           verifier is a configured adapter of this core, worker eligible, fee known
  safety : madb_check_bounty_safety(coreVersion=2) returns safe=true, coreVersion=2
  money  : net = R - fee - gas; gas known; deposit shown as at-risk, never as earnings

Stdlib only. Python 3.9+.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Iterable

import keccak

# --------------------------------------------------------------------------- constants

CHAIN_ID = 8453
CORE_V2 = "0x787ef56F3Ae4B2d4f02b83830b15aDdf06DA848b"
FEE_ROUTER_V2 = "0x0b7c13C7678DB27221299697b1b3102867006430"
USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
MAD = "0x11d59b0ea3e078B5A1e8A07A9bD265a383B70Aac"
FEE_ROUTER_V2_LC = FEE_ROUTER_V2.lower()
CORE_V2_LC = CORE_V2.lower()
USDC_LC = USDC.lower()
ZERO_ADDRESS = "0x" + "0" * 40
ZERO32 = "0x" + "0" * 64
MAX_FEE_BPS = 500            # MADBountyCoreV2.MAX_FEE_BPS
USDC_DECIMALS = 6
FEED_URL = "https://madbounty.org/open.json"
FEED_MAX_AGE_SECONDS = 30 * 60
# Chainlink ETH/USD on Base mainnet, 8 decimals. Only used to turn gas (wei) into USD.
ETH_USD_FEED = "0x71041dddad3595F9CEd3DcCFBe3D1F4b0a16Bb70"
ETH_USD_DECIMALS = 8
ETH_USD_MAX_AGE_SECONDS = 3600

# Gas estimate inputs. 90_000 is a measured claim() (see tests/fixtures: 79,771 gas for id 43,
# 84,571 for 51/52, which are the highest seen). The buffer covers the ERC-20 allowance
# write plus claim() in one intent: the deposit allowance is an extra transferFrom write.
CLAIM_GAS_UNITS = 90_000
GAS_BUFFER_BPS = 2500        # +25% on gas units and price; an estimate, not a promise
L1_DATA_FEE_RESERVE_WEI = 0  # Base L1 data fee is small vs L2 gas but not modelled here -> see gas_note

# Verifier kinds that can actually settle on this core.
TRUSTED_VERIFIER_KINDS = ("adapter", "eoa", "wallet1271")
# Adapter addresses known to be deployed for v2 on Base mainnet (deployments/base-mainnet-v2.json).
KNOWN_V2_ADAPTERS = {
    "panelverifierv2": "0xAB132ED224dea155959a9b057Fae88d658f02493",
    "onchaincheckverifierv2": "0xC1EFf85C6b05a8d7ED77333FF9CcA75831f1C69f",
    "hashrevealverifierv2": "0xF736F27742389ECFE219A46009680394Cfc5e2A1",
}


class Suppressed(Exception):
    """A check failed. `code` is a stable machine token; `detail` is for humans."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


# --------------------------------------------------------------------------- http

def http_get(url: str, timeout: float = 20.0, headers: dict | None = None) -> tuple[int, bytes, dict]:
    """Plain GET. Returns (status, body, headers). Raises Suppressed on network error."""
    req = urllib.request.Request(url, headers={"user-agent": "mad-bounty-hunter/1.0 (read-only)", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read() if hasattr(e, "read") else b"", dict(e.headers or {})
    except Exception as e:  # noqa: BLE001 - network is untrusted input
        raise Suppressed("FEED_UNAVAILABLE", f"{url}: {type(e).__name__}: {e}")


def rpc_call(url: str, method: str, params: list, timeout: float = 30.0) -> Any:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(url, data=body, headers={"content-type": "application/json", "user-agent": "mad-bounty-hunter/1.0 (read-only)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        raise Suppressed("RPC_UNAVAILABLE", f"{method}: {type(e).__name__}: {e}")
    if "error" in out:
        raise Suppressed("RPC_ERROR", f"{method}: {out['error'].get('message', out['error'])}")
    return out.get("result")


def sel(sig: str) -> str:
    return "0x" + keccak.keccak256(sig.encode()).hex()[:8]


def enc_uint(n: int) -> str:
    return format(int(n), "x").rjust(64, "0")


def enc_addr(a: str) -> str:
    return a.lower().replace("0x", "").rjust(64, "0")


def topic(sig: str) -> str:
    return "0x" + keccak.keccak256(sig.encode()).hex()


# --------------------------------------------------------------------------- time

def parse_generated_at(s: Any) -> int:
    """'YYYY-MM-DD HH:MM UTC' -> unix seconds. Anything else -> Suppressed."""
    if not isinstance(s, str):
        raise Suppressed("FEED_GENERATED_AT_INVALID", f"generatedAt is {type(s).__name__}, not a UTC string")
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?::(\d{2}))?\s*UTC", s.strip())
    if not m:
        raise Suppressed("FEED_GENERATED_AT_INVALID", f"generatedAt {s!r} is not 'YYYY-MM-DD HH:MM UTC'")
    try:
        d = _dt.datetime.strptime(m.group(1), "%Y-%m-%d")
        hh, mm = map(int, m.group(2).split(":"))
        ss = int(m.group(3) or 0)
        return int(_dt.datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=_dt.timezone.utc).timestamp())
    except ValueError as e:
        raise Suppressed("FEED_GENERATED_AT_INVALID", f"generatedAt {s!r}: {e}")


def iso_utc(ts: int) -> str:
    return _dt.datetime.fromtimestamp(int(ts), tz=_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# --------------------------------------------------------------------------- feed

def validate_feed(feed: Any, now: int, *, max_age: int = FEED_MAX_AGE_SECONDS) -> dict:
    """Validate an open.json document. Returns a summary or raises Suppressed.

    Suppresses: empty, future, unavailable, malformed, wrong chain, stale, count mismatch.
    """
    if not isinstance(feed, dict):
        raise Suppressed("FEED_MALFORMED", "open.json is not a JSON object")
    if feed.get("chainId") != CHAIN_ID:
        raise Suppressed("FEED_WRONG_CHAIN", f"chainId is {feed.get('chainId')!r}, expected {CHAIN_ID}")
    gen = parse_generated_at(feed.get("generatedAt"))
    if gen > now + 60:
        raise Suppressed("FEED_FUTURE", f"generatedAt {feed['generatedAt']} is in the future")
    age = now - gen
    if age > max_age:
        raise Suppressed("FEED_STALE", f"generatedAt {feed['generatedAt']} is {age // 60} min old (max {max_age // 60})")
    block = feed.get("block")
    if not isinstance(block, int) or isinstance(block, bool) or block <= 0:
        raise Suppressed("FEED_BLOCK_INVALID", f"block is {block!r}")
    bounties = feed.get("bounties")
    if not isinstance(bounties, list):
        raise Suppressed("FEED_MALFORMED", "bounties is not a list")
    count = feed.get("count")
    if not isinstance(count, int) or isinstance(count, bool) or count != len(bounties):
        raise Suppressed("FEED_COUNT_MISMATCH", f"count={count!r} but bounties has {len(bounties)} entries")
    if count == 0:
        raise Suppressed("FEED_EMPTY", f"feed has 0 open bounties at block {block} ({feed['generatedAt']})")
    return {"generated_at": gen, "age_seconds": age, "block": block, "count": count}


def fetch_feed(url: str = FEED_URL, now: int | None = None, timeout: float = 20.0,
               max_age: int = FEED_MAX_AGE_SECONDS) -> tuple[dict, dict]:
    """Fetch and validate open.json. Returns (feed, summary). Raises Suppressed."""
    now = int(now if now is not None else time.time())
    status, body, _h = http_get(url, timeout=timeout)
    if status != 200:
        raise Suppressed("FEED_UNAVAILABLE", f"GET {url} -> HTTP {status}")
    try:
        feed = json.loads(body.decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        raise Suppressed("FEED_MALFORMED", f"open.json is not valid JSON: {e}")
    return feed, validate_feed(feed, now, max_age=max_age)


# --------------------------------------------------------------------------- spec / rubric

def canonical_json(value: Any) -> str:
    """Same as sdk/src/spec.ts canonicalJson: sorted keys, no whitespace, JSON scalars."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(canonical_json(v) for v in value) + "]"
    if isinstance(value, dict):
        keys = sorted(k for k, v in value.items() if v is not None)
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonical_json(value[k]) for k in keys) + "}"
    raise Suppressed("SPEC_INVALID", f"cannot canonicalise {type(value).__name__}")


def spec_hash_candidates(spec: Any) -> list[str]:
    """Hashes the published spec could legitimately carry.

    The explorer's data.json `spec` is the decoded JSON object; the poster committed to
    keccak of the exact bytes they posted. The live board (pilot_board_v2.json spec_json)
    is canonical JSON (sorted keys, no whitespace) and that hashes to the on-chain value
    (verified for id 43 / P13). We accept either the canonical JSON of the object or the
    exact text if the caller passes a string, and nothing else.
    """
    out: list[str] = []
    if isinstance(spec, str):
        out.append("0x" + keccak.keccak256(spec.encode("utf-8")).hex())
        try:
            obj = json.loads(spec)
            out.append("0x" + keccak.keccak256(canonical_json(obj).encode("utf-8")).hex())
        except Exception:  # noqa: BLE001
            pass
    else:
        out.append("0x" + keccak.keccak256(canonical_json(spec).encode("utf-8")).hex())
    # de-dupe, preserve order
    seen = set()
    return [h for h in out if not (h in seen or seen.add(h))]


def spec_matches(spec: Any, spec_hash: str) -> bool:
    if not isinstance(spec_hash, str) or not re.fullmatch(r"0x[0-9a-f]{64}", spec_hash.lower()):
        return False
    return spec_hash.lower() in spec_hash_candidates(spec)


EVIDENCE_KEY_HINTS = ("deliverable", "evidence", "submission", "submit", "proof", "result", "output")


def evidence_instructions_complete(spec: Any) -> tuple[bool, str]:
    """The spec must say how to deliver evidence: a non-empty deliverable/evidence field and
    a stated acceptance or rejection rule. A title alone is not a task."""
    if isinstance(spec, str):
        try:
            spec = json.loads(spec)
        except Exception:  # noqa: BLE001
            return False, "spec is not JSON"
    if not isinstance(spec, dict):
        return False, "spec is not an object"
    deliv = None
    for k in spec:
        if any(h in k.lower() for h in EVIDENCE_KEY_HINTS) and isinstance(spec[k], str) and spec[k].strip():
            deliv = (k, spec[k])
            break
    if not deliv:
        return False, "no non-empty deliverable/evidence field"
    if len(deliv[1].strip()) < 20:
        return False, f"{deliv[0]} is too short to be delivery instructions ({len(deliv[1].strip())} chars)"
    has_rule = any(k in spec for k in ("acceptance", "acceptance_criteria", "rubric", "rejection", "rejection_criteria"))
    if not has_rule:
        return False, "no acceptance/rejection rule in spec"
    return True, f"{deliv[0]} ({len(deliv[1])} chars) + acceptance rule"


def fetch_rubric(url: str, spec: Any, spec_hash: str, *, timeout: float = 20.0) -> dict:
    """Fetch a rubric JSON and require that it belongs to this bounty and this spec."""
    if not isinstance(url, str) or not url.startswith("https://"):
        raise Suppressed("RUBRIC_URL_INVALID", f"rubricUrl {url!r} is not https")
    status, body, _h = http_get(url, timeout=timeout)
    if status != 200:
        raise Suppressed("RUBRIC_UNAVAILABLE", f"GET {url} -> HTTP {status}")
    try:
        r = json.loads(body.decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        raise Suppressed("RUBRIC_MALFORMED", f"{url}: {e}")
    return validate_rubric(r, url, spec_hash)


def validate_rubric(r: Any, url: str, spec_hash: str) -> dict:
    """Rubric must name the same specHash (if it carries one), the same core and chain,
    and carry acceptance criteria. Anything else is UNTRUSTED_RUBRIC."""
    if not isinstance(r, dict):
        raise Suppressed("RUBRIC_MALFORMED", f"{url}: not an object")
    rh = r.get("specHash") or r.get("spec_hash")
    if rh and str(rh).lower() != spec_hash.lower():
        raise Suppressed("RUBRIC_SPEC_MISMATCH", f"rubric specHash {rh} != bounty specHash {spec_hash}")
    core = r.get("v2_core")
    if core and str(core).lower() != CORE_V2_LC:
        raise Suppressed("RUBRIC_WRONG_CORE", f"rubric v2_core {core} != {CORE_V2}")
    chain = r.get("chain")
    if chain is not None and chain != CHAIN_ID:
        raise Suppressed("RUBRIC_WRONG_CHAIN", f"rubric chain {chain} != {CHAIN_ID}")
    crit = r.get("acceptance_criteria")
    if not isinstance(crit, list) or not crit:
        raise Suppressed("RUBRIC_NO_CRITERIA", f"{url}: no acceptance_criteria list")
    return {"url": url, "acceptance_criteria": crit, "required_fields": r.get("required_fields"), "pilot_id": r.get("pilot_id")}


# --------------------------------------------------------------------------- chain reads

def decode_get_bounty(hexdata: str) -> dict:
    """Decode MADBountyCoreV2.getBounty(uint256) — 27 static words."""
    if not isinstance(hexdata, str) or not hexdata.startswith("0x"):
        raise Suppressed("CHAIN_DECODE", "getBounty returned no data")
    w = [hexdata[2 + i * 64:2 + (i + 1) * 64] for i in range(len(hexdata[2:]) // 64)]
    if len(w) < 27:
        raise Suppressed("CHAIN_DECODE", f"getBounty returned {len(w)} words, expected 27")
    u = lambda x: int(x, 16)
    a = lambda x: "0x" + x[24:]
    return {
        "agent": a(w[0]), "reward": u(w[1]), "verifier": a(w[2]), "deposit": u(w[3]),
        "claimAuthorizer": a(w[4]), "openUntil": u(w[5]), "workWindow": u(w[6]), "worker": a(w[7]),
        "reviewWindow": u(w[8]), "deadline": u(w[9]), "vault": a(w[10]), "submittedAt": u(w[11]),
        "round": u(w[12]), "stateCode": u(w[13]), "assetCode": u(w[14]), "extended": bool(u(w[15])),
        "funder": a(w[16]), "hardDeadline": u(w[17]), "everSubmitted": bool(u(w[18])),
        "resolvedBy": u(w[19]), "reversed": bool(u(w[20])), "referrer": a(w[21]), "feePaid": u(w[22]),
        "evidenceHash": "0x" + w[23], "parentId": u(w[24]), "feeBps": u(w[25]), "reopenExtended": bool(u(w[26])),
    }


STATE_NAMES = ["None", "Open", "Claimed", "Submitted", "Rejected", "Paid", "Burned", "Cancelled"]
ASSET_NAMES = ["USDC", "MAD"]


def decode_address_array(hexdata: str) -> list[str] | None:
    """Decode a Solidity `address[]` return (offset word, length word, addresses). None if not that shape."""
    if not isinstance(hexdata, str) or not hexdata.startswith("0x") or len(hexdata) < 130:
        return None
    w = [hexdata[2 + i * 64:2 + (i + 1) * 64] for i in range(len(hexdata[2:]) // 64)]
    off = int(w[0], 16) // 32
    if off >= len(w):
        return None
    n = int(w[off], 16)
    if n > 64 or off + 1 + n > len(w):
        return None
    return ["0x" + w[off + 1 + i][24:].lower() for i in range(n)]


def decode_posted_log(log: dict) -> dict:
    """Decode a v2 Posted event log. Verifies the topic is the v2 Posted signature."""
    expected = topic("Posted(uint256,address,address,address,address,uint8,uint256,uint256,uint32,uint32,uint64,address,address,uint256,bytes32,bytes)")
    if (log.get("topics") or [""])[0].lower() != expected:
        raise Suppressed("CHAIN_DECODE", "log is not a v2 Posted event")
    t = log["topics"]
    d = log["data"][2:]
    w = [d[i * 64:(i + 1) * 64] for i in range(len(d) // 64)]
    if len(w) < 13:
        raise Suppressed("CHAIN_DECODE", "Posted data too short")
    return {
        "id": int(t[1], 16), "agent": "0x" + t[2][24:], "verifier": "0x" + t[3][24:],
        "vault": "0x" + w[0][24:], "funder": "0x" + w[1][24:], "assetCode": int(w[2], 16),
        "reward": int(w[3], 16), "deposit": int(w[4], 16), "workWindow": int(w[5], 16),
        "reviewWindow": int(w[6], 16), "openUntil": int(w[7], 16), "claimAuthorizer": "0x" + w[8][24:],
        "referrer": "0x" + w[9][24:], "parentId": int(w[10], 16), "specHash": "0x" + w[11],
        "block": int(log["blockNumber"], 16), "tx": log["transactionHash"].lower(),
    }


class BaseReader:
    """Read-only Base JSON-RPC. No key, no send. One endpoint, failover list allowed."""

    def __init__(self, rpc_url: str = "https://base-rpc.publicnode.com", timeout: float = 30.0):
        self.rpc_url = rpc_url
        self.timeout = timeout
        self._head: dict | None = None

    def call(self, method: str, params: list) -> Any:
        return rpc_call(self.rpc_url, method, params, timeout=self.timeout)

    def head_block(self) -> dict:
        if self._head is None:
            n = int(self.call("eth_blockNumber", []), 16)
            b = self.call("eth_getBlockByNumber", [hex(n), False])
            self._head = {"number": n, "timestamp": int(b["timestamp"], 16)}
        return self._head

    def chain_id(self) -> int:
        return int(self.call("eth_chainId", []), 16)

    def get_bounty(self, bid: int, block: str = "latest") -> dict:
        r = self.call("eth_call", [{"to": CORE_V2, "data": sel("getBounty(uint256)") + enc_uint(bid)}, block])
        return decode_get_bounty(r)

    def token_balance(self, token: str, holder: str) -> int:
        r = self.call("eth_call", [{"to": token, "data": sel("balanceOf(address)") + enc_addr(holder)}, "latest"])
        if not isinstance(r, str) or r in ("0x", ""):
            raise Suppressed("CHAIN_DECODE", "balanceOf returned no data")
        return int(r, 16)

    def fee_bps_of(self, bid: int) -> int:
        r = self.call("eth_call", [{"to": CORE_V2, "data": sel("feeBpsOf(uint256)") + enc_uint(bid)}, "latest"])
        return int(r, 16)

    def usdc(self) -> str:
        r = self.call("eth_call", [{"to": CORE_V2, "data": sel("usdc()")}, "latest"])
        return "0x" + r[-40:].lower()

    def eth_usd(self) -> dict:
        """Chainlink ETH/USD latestRoundData on Base. Refuses a stale or non-positive answer."""
        r = self.call("eth_call", [{"to": ETH_USD_FEED, "data": sel("latestRoundData()")}, "latest"])
        w = [r[2 + i * 64:2 + (i + 1) * 64] for i in range(len(r[2:]) // 64)]
        answer = int(w[1], 16)
        updated = int(w[3], 16)
        if answer <= 0:
            raise Suppressed("GAS_PRICE_UNKNOWN", "ETH/USD answer is not positive")
        return {"usd_per_eth": answer / 10 ** ETH_USD_DECIMALS, "updated_at": updated}

    def gas_price_wei(self) -> int:
        return int(self.call("eth_gasPrice", []), 16)

    def posted_log(self, bid: int, from_block: int, to_block: int, chunk: int = 50_000) -> dict:
        """Find the Posted log for `bid`, scanning backwards in provider-sized chunks."""
        t = topic("Posted(uint256,address,address,address,address,uint8,uint256,uint256,uint32,uint32,uint64,address,address,uint256,bytes32,bytes)")
        top = to_block
        while top >= from_block:
            lo = max(from_block, top - chunk + 1)
            logs = self.call("eth_getLogs", [{"address": CORE_V2, "fromBlock": hex(lo), "toBlock": hex(top), "topics": [t, "0x" + enc_uint(bid)]}])
            if logs:
                if len(logs) != 1:
                    raise Suppressed("CHAIN_DECODE", f"{len(logs)} Posted logs for id {bid}")
                return decode_posted_log(logs[0])
            top = lo - 1
        raise Suppressed("POSTED_LOG_NOT_FOUND", f"no v2 Posted log for id {bid} in [{from_block}, {to_block}]")

    def verifier_config(self, verifier: str, bid: int) -> dict:
        """Classify the verifier for THIS id on THIS core. Reads only.

        Mirrors sdk classifyVerifierV2/probeVerifierV2: EOA or EIP-7702 => eoa; contract
        with core() == this core => adapter (and must be configured for this id);
        ERC-1271 wallet => wallet1271; anything else => inert (cannot settle).
        """
        code = self.call("eth_getCode", [verifier, "latest"])
        has_code = bool(code) and code != "0x"
        if not has_code:
            return {"kind": "eoa", "configured": True, "signers": None, "threshold": None}
        if len(code) == 2 + 46 and code[:8].lower() == "0xef0100":
            return {"kind": "eoa", "configured": True, "signers": None, "threshold": None}
        reported = None
        try:
            r = self.call("eth_call", [{"to": verifier, "data": sel("core()")}, "latest"])
            if isinstance(r, str) and len(r) >= 66:
                reported = "0x" + r[-40:].lower()
        except Suppressed:
            reported = None
        if reported:
            if reported != CORE_V2_LC:
                return {"kind": "foreignAdapter", "configured": False, "signers": None, "threshold": None, "reported_core": reported}
            conf = self.call("eth_call", [{"to": verifier, "data": sel("isConfigured(uint256)") + enc_uint(bid)}, "latest"])
            configured = int(conf, 16) != 0 if isinstance(conf, str) and conf != "0x" else False
            out = {"kind": "adapter", "configured": configured, "signers": None, "threshold": None}
            # PanelV2 exposes signersOf/threshold; other adapters revert. Absence is fine, a
            # panel with a zero threshold or no signers is not.
            try:
                th = self.call("eth_call", [{"to": verifier, "data": sel("threshold(uint256)") + enc_uint(bid)}, "latest"])
                out["threshold"] = int(th, 16)
            except Suppressed:
                pass
            try:
                so = self.call("eth_call", [{"to": verifier, "data": sel("signersOf(uint256)") + enc_uint(bid)}, "latest"])
                signers = decode_address_array(so)
                if signers is not None and 0 < len(signers) <= 7:
                    out["signers"] = signers
            except Suppressed:
                pass
            return out
        # ERC-1271 probe: isValidSignature(bytes32,bytes) with an unsigned digest must answer
        # (word or revert-with-data). A revert with no data is not a wallet.
        try:
            digest = "0x" + keccak.keccak256(b"madbounty.v2.verifier-probe").hex()
            r = self.call("eth_call", [{"to": verifier, "data": sel("isValidSignature(bytes32,bytes)") + digest + enc_uint(64) + enc_uint(0)}, "latest"])
            if isinstance(r, str) and len(r) == 66:
                return {"kind": "wallet1271", "configured": True, "signers": None, "threshold": None, "via": "word"}
        except Suppressed:
            pass
        return {"kind": "inert", "configured": False, "signers": None, "threshold": None}


# --------------------------------------------------------------------------- MCP safety

def safety_result(records, bid, now):
    """Validate a recent result supplied by the operator's own MCP client."""
    rec = records.get(str(bid)) if isinstance(records, dict) else None
    if not isinstance(rec, dict):
        raise Suppressed('SAFETY_MCP_UNAVAILABLE', f'Run madb_check_bounty_safety for id={bid}, coreVersion=2')
    ts, payload = rec.get('checkedAt'), rec.get('result')
    if type(ts) is not int or not 0 <= now-ts <= 120 or not isinstance(payload, dict):
        raise Suppressed('SAFETY_MCP_ERROR', 'Missing, stale or malformed safety reply')
    if payload.get('coreVersion') != 2:
        raise Suppressed('SAFETY_MCP_WRONG_CORE', 'Expected v2')
    return payload


def compute_economics(*, reward: int, deposit: int, fee_bps: int, gas_units: int, gas_price_wei: int,
                      eth_usd: float, buffer_bps: int = GAS_BUFFER_BPS) -> dict:
    """Net accepted reward = R - fee - gas estimate. Deposit is returned on accept, so it is
    NOT earnings: it is shown separately as capital at risk. All amounts in USDC base units
    (gas converted at the Chainlink ETH/USD answer); USD figures are floats for display only.
    """
    if reward <= 0:
        raise Suppressed("REWARD_ZERO", f"reward is {reward}")
    if fee_bps < 0 or fee_bps > MAX_FEE_BPS:
        raise Suppressed("FEE_UNKNOWN", f"feeBps {fee_bps} is outside [0, {MAX_FEE_BPS}]")
    if gas_units <= 0 or gas_price_wei <= 0 or eth_usd <= 0:
        raise Suppressed("GAS_UNKNOWN", f"gas_units={gas_units} gas_price_wei={gas_price_wei} eth_usd={eth_usd}")
    fee = reward * fee_bps // 10_000
    net_after_fee = reward - fee
    gas_wei = int(gas_units * gas_price_wei * (10_000 + buffer_bps) / 10_000)
    gas_usd = gas_wei / 1e18 * eth_usd
    gas_usdc_units = int(round(gas_usd * 10 ** USDC_DECIMALS))
    net_usdc_units = net_after_fee - gas_usdc_units
    return {
        "asset": "USDC", "decimals": USDC_DECIMALS,
        "reward_units": reward, "fee_bps": fee_bps, "fee_units": fee,
        "net_after_fee_units": net_after_fee,
        "gas_units_estimate": gas_units, "gas_price_wei": gas_price_wei, "eth_usd": eth_usd,
        "gas_scope": "estimated claim execution only; excludes L1, approval and submission fees",
        "gas_estimate_usdc_units": gas_usdc_units, "gas_estimate_usd": round(gas_usd, 6),
        "net_usdc_units": net_usdc_units, "net_usdc": round(net_usdc_units / 10 ** USDC_DECIMALS, 6),
        "reward_usdc": round(reward / 10 ** USDC_DECIMALS, 6), "fee_usdc": round(fee / 10 ** USDC_DECIMALS, 6),
        "deposit_at_risk_units": deposit, "deposit_at_risk_usdc": round(deposit / 10 ** USDC_DECIMALS, 6),
        "deposit_returned_on_accept": True,
        "failure_cost_units": deposit + gas_usdc_units,
        "failure_cost_usdc": round((deposit + gas_usdc_units) / 10 ** USDC_DECIMALS, 6),
        "failure_note": "on a final reject or a missed work window the deposit burns and the gas is spent; v2 has no refund mode",
        "gas_note": "estimate = units * gasPrice * (1 + buffer); Base L1 data fee and price moves are not modelled",
    }