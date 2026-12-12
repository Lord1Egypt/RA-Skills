"""Snowball context-replay attribution, model pricing, cache-collapse & compaction math."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from log_parsers import SessionRecord, ToolInjection, TurnRecord


@dataclass(frozen=True)
class ModelPricing:
    name: str
    input_per_m: float
    output_per_m: float
    cache_read_per_m: float
    cache_write_per_m: float


# Real-world USD per 1,000,000 tokens
MODEL_PRICING_TABLE: List[Tuple[str, ModelPricing]] = [
    ("claude-opus-4", ModelPricing("claude-opus-4", 15.00, 75.00, 1.50, 18.75)),
    ("claude-3-opus", ModelPricing("claude-3-opus", 15.00, 75.00, 1.50, 18.75)),
    ("opus", ModelPricing("claude-opus", 15.00, 75.00, 1.50, 18.75)),
    ("claude-sonnet-4", ModelPricing("claude-sonnet-4", 3.00, 15.00, 0.30, 3.75)),
    ("claude-3-7-sonnet", ModelPricing("claude-3-7-sonnet", 3.00, 15.00, 0.30, 3.75)),
    ("claude-3-5-sonnet", ModelPricing("claude-3-5-sonnet", 3.00, 15.00, 0.30, 3.75)),
    ("sonnet", ModelPricing("claude-sonnet", 3.00, 15.00, 0.30, 3.75)),
    ("claude-haiku-4", ModelPricing("claude-haiku-4", 0.80, 4.00, 0.08, 1.00)),
    ("claude-3-5-haiku", ModelPricing("claude-3-5-haiku", 0.80, 4.00, 0.08, 1.00)),
    ("haiku", ModelPricing("claude-haiku", 0.80, 4.00, 0.08, 1.00)),
    ("gpt-5", ModelPricing("gpt-5", 1.25, 10.00, 0.125, 1.25)),
    ("gpt-4o-mini", ModelPricing("gpt-4o-mini", 0.15, 0.60, 0.075, 0.15)),
    ("gpt-4o", ModelPricing("gpt-4o", 2.50, 10.00, 1.25, 2.50)),
    ("o3", ModelPricing("o3", 10.00, 40.00, 2.50, 10.00)),
    ("o1", ModelPricing("o1", 15.00, 60.00, 7.50, 15.00)),
    ("gemini-2.5-flash", ModelPricing("gemini-2.5-flash", 0.30, 2.50, 0.075, 0.30)),
    ("gemini-2.5-pro", ModelPricing("gemini-2.5-pro", 1.25, 10.00, 0.3125, 1.25)),
    ("gemini-flash", ModelPricing("gemini-flash", 0.30, 2.50, 0.075, 0.30)),
    ("gemini", ModelPricing("gemini-pro", 1.25, 10.00, 0.3125, 1.25)),
]

DEFAULT_PRICING = ModelPricing("claude-sonnet-4", 3.00, 15.00, 0.30, 3.75)


def resolve_pricing(model_name: str) -> ModelPricing:
    """Fuzzy-match a model identifier to its per-million-token pricing."""
    norm = (model_name or "").strip().lower()
    if not norm:
        return DEFAULT_PRICING
    for needle, pricing in MODEL_PRICING_TABLE:
        if needle in norm:
            return pricing
    return DEFAULT_PRICING


def turn_cost_usd(turn: TurnRecord, pricing: Optional[ModelPricing] = None) -> float:
    p = pricing or resolve_pricing(turn.model)
    return (
        (turn.input_tokens / 1_000_000.0) * p.input_per_m
        + (turn.output_tokens / 1_000_000.0) * p.output_per_m
        + (turn.cache_read_tokens / 1_000_000.0) * p.cache_read_per_m
        + (turn.cache_creation_tokens / 1_000_000.0) * p.cache_write_per_m
    )


@dataclass
class CacheCollapseEvent:
    session_id: str
    turn_index: int
    prev_cache_read: int
    curr_cache_read: int
    drop_ratio: float
    extra_cost_usd: float


@dataclass
class CompactionEvent:
    session_id: str
    turn_index: int
    prev_context_tokens: int
    curr_context_tokens: int


@dataclass
class VampireSummary:
    category: str
    target: str
    tool_name: str
    occurrences: int
    payload_bytes: int
    initial_tokens: int
    total_replays: int
    snowball_tokens: int
    snowball_cost_usd: float
    waste_reason: str = ""


@dataclass
class SessionAutopsy:
    session_id: str
    source: str
    source_path: str
    model: str
    turn_count: int
    total_input_tokens: int
    total_output_tokens: int
    total_cache_read_tokens: int
    total_cache_creation_tokens: int
    total_cost_usd: float
    waste_cost_usd: float
    waste_ratio: float
    cache_collapses: List[CacheCollapseEvent] = field(default_factory=list)
    compactions: List[CompactionEvent] = field(default_factory=list)
    vampires: List[VampireSummary] = field(default_factory=list)


@dataclass
class AggregateAutopsy:
    sessions_analyzed: int
    total_turns: int
    total_tokens: int
    total_cost_usd: float
    waste_cost_usd: float
    waste_ratio: float
    cache_collapse_count: int
    compaction_count: int
    projected_monthly_savings_usd: float
    projection_basis: str
    top_vampires: List[VampireSummary] = field(default_factory=list)
    cache_collapses: List[CacheCollapseEvent] = field(default_factory=list)
    compactions: List[CompactionEvent] = field(default_factory=list)
    sessions: List[SessionAutopsy] = field(default_factory=list)


def detect_compactions(session: SessionRecord) -> List[CompactionEvent]:
    """Identify context compaction amnesia events (explicit flag or >55% context drop)."""
    events: List[CompactionEvent] = []
    turns = session.turns
    for i in range(1, len(turns)):
        prev = turns[i - 1]
        curr = turns[i]
        prev_ctx = prev.total_context_tokens
        curr_ctx = curr.total_context_tokens
        implicit_drop = prev_ctx >= 25_000 and curr_ctx < prev_ctx * 0.45
        if curr.is_compaction or implicit_drop:
            events.append(
                CompactionEvent(
                    session_id=session.session_id,
                    turn_index=curr.turn_index,
                    prev_context_tokens=prev_ctx,
                    curr_context_tokens=curr_ctx,
                )
            )
    return events


def detect_cache_collapses(
    session: SessionRecord,
    compaction_turns: Optional[Set[int]] = None,
) -> List[CacheCollapseEvent]:
    """Detect prompt-cache collapse cliffs where cache_read drops >50% between adjacent non-compaction turns."""
    comp_set = compaction_turns if compaction_turns is not None else {c.turn_index for c in detect_compactions(session)}
    events: List[CacheCollapseEvent] = []
    turns = session.turns
    for i in range(1, len(turns)):
        prev = turns[i - 1]
        curr = turns[i]
        if curr.turn_index in comp_set:
            continue
        if prev.cache_read_tokens < 10_000:
            continue
        if curr.cache_read_tokens < prev.cache_read_tokens * 0.5:
            dropped = prev.cache_read_tokens - curr.cache_read_tokens
            drop_ratio = dropped / float(prev.cache_read_tokens)
            pricing = resolve_pricing(curr.model)
            # Re-tokenized portion pays full input / cache-write instead of cache-read
            recomputed = min(dropped, max(curr.input_tokens + curr.cache_creation_tokens, dropped // 2))
            if curr.cache_creation_tokens > 0:
                delta_rate = max(0.0, pricing.cache_write_per_m - pricing.cache_read_per_m)
            else:
                delta_rate = max(0.0, pricing.input_per_m - pricing.cache_read_per_m)
            extra_usd = (recomputed / 1_000_000.0) * delta_rate
            events.append(
                CacheCollapseEvent(
                    session_id=session.session_id,
                    turn_index=curr.turn_index,
                    prev_cache_read=prev.cache_read_tokens,
                    curr_cache_read=curr.cache_read_tokens,
                    drop_ratio=drop_ratio,
                    extra_cost_usd=extra_usd,
                )
            )
    return events


def compute_injection_snowball(
    injection: ToolInjection,
    turns: List[TurnRecord],
    compaction_turns: Set[int],
    collapse_turns: Set[int],
) -> Tuple[int, int, float]:
    """Compute (replays, snowball_tokens, snowball_cost_usd) for a single injected payload."""
    tokens = max(0, injection.estimated_tokens)
    if tokens == 0 or not turns:
        return (0, 0, 0.0)

    # Locate position of the injection's turn in `turns`
    pos = -1
    for idx, t in enumerate(turns):
        if t.turn_index == injection.turn_index:
            pos = idx
            break
    if pos < 0:
        pos = min(max(0, injection.turn_index), len(turns) - 1)

    # Survives until next compaction turn (exclusive) or end of session
    end_pos = len(turns)
    for idx in range(pos + 1, len(turns)):
        if turns[idx].turn_index in compaction_turns:
            end_pos = idx
            break

    replays = max(0, end_pos - (pos + 1))
    snowball_tokens = tokens * (1 + replays)

    # Initial injection write cost
    first_turn = turns[pos]
    first_pricing = resolve_pricing(first_turn.model)
    next_has_cache_write = (pos + 1 < len(turns) and turns[pos + 1].cache_creation_tokens > 0)
    if first_turn.cache_creation_tokens > 0 or next_has_cache_write:
        cost_usd = (tokens / 1_000_000.0) * first_pricing.cache_write_per_m
    else:
        cost_usd = (tokens / 1_000_000.0) * first_pricing.input_per_m

    # Compounding replay cost on every subsequent turn until compaction/end
    for idx in range(pos + 1, end_pos):
        rt = turns[idx]
        rp = resolve_pricing(rt.model)
        if rt.turn_index in collapse_turns or rt.cache_read_tokens == 0:
            rate = rp.cache_write_per_m if rt.cache_creation_tokens > 0 else rp.input_per_m
        else:
            rate = rp.cache_read_per_m
        cost_usd += (tokens / 1_000_000.0) * rate

    return (replays, snowball_tokens, cost_usd)


def analyze_session(session: SessionRecord) -> SessionAutopsy:
    """Run full snowball cost attribution and anomaly detection on one session."""
    compactions = detect_compactions(session)
    comp_turns = {c.turn_index for c in compactions}
    collapses = detect_cache_collapses(session, compaction_turns=comp_turns)
    collapse_turns = {c.turn_index for c in collapses}

    total_inp = 0
    total_out = 0
    total_cr = 0
    total_cc = 0
    total_cost = 0.0

    for t in session.turns:
        total_inp += t.input_tokens
        total_out += t.output_tokens
        total_cr += t.cache_read_tokens
        total_cc += t.cache_creation_tokens
        total_cost += turn_cost_usd(t)

    grouped: Dict[Tuple[str, str], VampireSummary] = {}
    vampire_waste_usd = 0.0

    for t in session.turns:
        for inj in t.injections:
            if not inj.is_waste:
                continue
            replays, sb_tokens, sb_cost = compute_injection_snowball(
                inj, session.turns, comp_turns, collapse_turns
            )
            vampire_waste_usd += sb_cost
            key = (inj.category, inj.target)
            if key in grouped:
                cur = grouped[key]
                cur.occurrences += 1
                cur.payload_bytes += inj.payload_bytes
                cur.initial_tokens += inj.estimated_tokens
                cur.total_replays += replays
                cur.snowball_tokens += sb_tokens
                cur.snowball_cost_usd += sb_cost
            else:
                grouped[key] = VampireSummary(
                    category=inj.category,
                    target=inj.target,
                    tool_name=inj.tool_name,
                    occurrences=1,
                    payload_bytes=inj.payload_bytes,
                    initial_tokens=inj.estimated_tokens,
                    total_replays=replays,
                    snowball_tokens=sb_tokens,
                    snowball_cost_usd=sb_cost,
                    waste_reason=inj.waste_reason,
                )

    collapse_penalty = sum(c.extra_cost_usd for c in collapses)
    # Avoid double-counting cache collapse cost already embedded inside waste injections:
    # count non-overlapping cache collapse overhead gently at 50% if vampires also triggered collapse
    extra_collapse = collapse_penalty * (0.5 if vampire_waste_usd > 0 else 1.0)
    raw_waste = vampire_waste_usd + extra_collapse
    waste_cost = min(total_cost, raw_waste) if total_cost > 0 else raw_waste
    waste_ratio = (waste_cost / total_cost) if total_cost > 0 else 0.0

    vampires_sorted = sorted(grouped.values(), key=lambda v: v.snowball_cost_usd, reverse=True)

    return SessionAutopsy(
        session_id=session.session_id,
        source=session.source,
        source_path=session.source_path,
        model=session.model,
        turn_count=len(session.turns),
        total_input_tokens=total_inp,
        total_output_tokens=total_out,
        total_cache_read_tokens=total_cr,
        total_cache_creation_tokens=total_cc,
        total_cost_usd=round(total_cost, 4),
        waste_cost_usd=round(waste_cost, 4),
        waste_ratio=round(max(0.0, min(1.0, waste_ratio)), 4),
        cache_collapses=collapses,
        compactions=compactions,
        vampires=vampires_sorted,
    )


def analyze_sessions(
    sessions: List[SessionRecord],
    days: int = 7,
    is_single_session_demo: bool = False,
) -> AggregateAutopsy:
    """Aggregate snowball autopsy across multiple sessions."""
    per_session = [analyze_session(s) for s in sessions]
    total_turns = sum(s.turn_count for s in per_session)
    total_tokens = sum(
        s.total_input_tokens + s.total_output_tokens + s.total_cache_read_tokens + s.total_cache_creation_tokens
        for s in per_session
    )
    total_cost = sum(s.total_cost_usd for s in per_session)
    waste_cost = sum(s.waste_cost_usd for s in per_session)
    waste_ratio = (waste_cost / total_cost) if total_cost > 0 else 0.0

    merged_vampires: Dict[Tuple[str, str], VampireSummary] = {}
    all_collapses: List[CacheCollapseEvent] = []
    all_compactions: List[CompactionEvent] = []

    for sa in per_session:
        all_collapses.extend(sa.cache_collapses)
        all_compactions.extend(sa.compactions)
        for v in sa.vampires:
            key = (v.category, v.target)
            if key in merged_vampires:
                cur = merged_vampires[key]
                cur.occurrences += v.occurrences
                cur.payload_bytes += v.payload_bytes
                cur.initial_tokens += v.initial_tokens
                cur.total_replays += v.total_replays
                cur.snowball_tokens += v.snowball_tokens
                cur.snowball_cost_usd += v.snowball_cost_usd
            else:
                merged_vampires[key] = VampireSummary(
                    category=v.category,
                    target=v.target,
                    tool_name=v.tool_name,
                    occurrences=v.occurrences,
                    payload_bytes=v.payload_bytes,
                    initial_tokens=v.initial_tokens,
                    total_replays=v.total_replays,
                    snowball_tokens=v.snowball_tokens,
                    snowball_cost_usd=v.snowball_cost_usd,
                    waste_reason=v.waste_reason,
                )

    top_vampires = sorted(merged_vampires.values(), key=lambda v: v.snowball_cost_usd, reverse=True)

    # Monthly savings projection (assuming 85% of avoidable waste is blocked by ignore rules + read_guard_hook)
    preventable_rate = 0.85
    if is_single_session_demo:
        # Typical power developer runs ~20 similar coding sessions/month
        projected_monthly = waste_cost * 20.0 * preventable_rate
        basis = "20 sessions/mo @ 85% auto-heal capture"
    else:
        window = max(1, days)
        projected_monthly = (waste_cost / float(window)) * 30.0 * preventable_rate
        basis = f"{window}d burn extrapolated to 30d @ 85% capture"

    return AggregateAutopsy(
        sessions_analyzed=len(per_session),
        total_turns=total_turns,
        total_tokens=total_tokens,
        total_cost_usd=round(total_cost, 4),
        waste_cost_usd=round(waste_cost, 4),
        waste_ratio=round(max(0.0, min(1.0, waste_ratio)), 4),
        cache_collapse_count=len(all_collapses),
        compaction_count=len(all_compactions),
        projected_monthly_savings_usd=round(projected_monthly, 2),
        projection_basis=basis,
        top_vampires=top_vampires,
        cache_collapses=all_collapses,
        compactions=all_compactions,
        sessions=per_session,
    )
