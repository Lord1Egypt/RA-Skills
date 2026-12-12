"""Distributed payment settlement, ledger reconciliation, and risk scoring engine.

This self-contained fixture module (>36 KB) demonstrates how hardfence/token-autopsy's
PreToolUse read_guard_hook blocks wasteful full-file reads and returns a compact
AST symbol + line-range skeleton (<500 tokens) so the agent can slice precisely.
"""

from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


class CurrencyCode(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    SGD = "SGD"
    CAD = "CAD"


class RiskVerdict(str, Enum):
    APPROVE = "approve"
    CHALLENGE = "challenge"
    HOLD_REVIEW = "hold_review"
    REJECT = "reject"


class SettlementState(str, Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    SETTLED = "settled"
    REFUNDED = "refunded"
    DISPUTED = "disputed"
    VOIDED = "voided"


@dataclass(frozen=True)
class Money:
    """Immutable fixed-precision monetary value with currency safety checks."""

    amount_minor: int
    currency: CurrencyCode

    def to_decimal(self) -> Decimal:
        scale = Decimal("1") if self.currency == CurrencyCode.JPY else Decimal("0.01")
        return (Decimal(self.amount_minor) * scale).quantize(scale, rounding=ROUND_HALF_UP)

    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")
        return Money(self.amount_minor + other.amount_minor, self.currency)

    def subtract(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")
        return Money(self.amount_minor - other.amount_minor, self.currency)

    def multiply_bps(self, basis_points: int) -> "Money":
        scaled = (Decimal(self.amount_minor) * Decimal(basis_points)) / Decimal(10_000)
        rounded = int(scaled.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return Money(rounded, self.currency)

    def is_positive(self) -> bool:
        return self.amount_minor > 0


@dataclass
class MerchantProfile:
    merchant_id: str
    legal_name: str
    country_code: str
    mcc_code: str
    daily_volume_limit_minor: int
    single_tx_limit_minor: int
    chargeback_rate_bps: int = 12
    reserve_rate_bps: int = 500
    payout_delay_days: int = 2
    high_risk_vertical: bool = False
    active: bool = True
    created_at_epoch: float = field(default_factory=time.time)

    def is_eligible_for_instant_payout(self) -> bool:
        if not self.active or self.high_risk_vertical:
            return False
        if self.chargeback_rate_bps > 50:
            return False
        tenure_days = (time.time() - self.created_at_epoch) / 86_400.0
        return tenure_days >= 30.0 or self.reserve_rate_bps >= 500


@dataclass
class PaymentIntent:
    intent_id: str
    merchant_id: str
    customer_id: str
    amount: Money
    card_bin: str
    card_country: str
    ip_country: str
    device_fingerprint: str
    idempotency_key: str
    state: SettlementState = SettlementState.PENDING
    metadata: Dict[str, str] = field(default_factory=dict)
    created_at_epoch: float = field(default_factory=time.time)

    def fingerprint_hash(self) -> str:
        raw = f"{self.merchant_id}:{self.customer_id}:{self.card_bin}:{self.device_fingerprint}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


@dataclass
class RiskSignal:
    rule_id: str
    weight: float
    reason: str
    severity: str = "medium"


@dataclass
class RiskAssessment:
    intent_id: str
    score: float
    verdict: RiskVerdict
    signals: List[RiskSignal] = field(default_factory=list)
    evaluated_at_iso: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def top_reasons(self, limit: int = 3) -> List[str]:
        ordered = sorted(self.signals, key=lambda s: s.weight, reverse=True)
        return [s.reason for s in ordered[:limit]]


@dataclass
class LedgerEntry:
    entry_id: str
    journal_id: str
    account_id: str
    direction: str  # "debit" or "credit"
    money: Money
    reference_id: str
    memo: str
    posted_at_epoch: float = field(default_factory=time.time)


@dataclass
class ReconciliationDiscrepancy:
    intent_id: str
    expected_minor: int
    actual_minor: int
    currency: CurrencyCode
    discrepancy_type: str
    notes: str


class VelocityTracker:
    """Sliding-window velocity counter for card BIN, customer, and device abuse detection."""

    def __init__(self, window_seconds: int = 3600) -> None:
        self.window_seconds = max(60, window_seconds)
        self._events: Dict[str, List[Tuple[float, int]]] = {}

    def record_event(self, bucket_key: str, amount_minor: int, now_epoch: Optional[float] = None) -> None:
        ts = now_epoch if now_epoch is not None else time.time()
        bucket = self._events.setdefault(bucket_key, [])
        bucket.append((ts, amount_minor))
        self._prune_bucket(bucket_key, ts)

    def _prune_bucket(self, bucket_key: str, now_epoch: float) -> None:
        cutoff = now_epoch - self.window_seconds
        entries = self._events.get(bucket_key, [])
        if not entries:
            return
        self._events[bucket_key] = [(ts, amt) for ts, amt in entries if ts >= cutoff]

    def count_in_window(self, bucket_key: str, now_epoch: Optional[float] = None) -> int:
        ts = now_epoch if now_epoch is not None else time.time()
        self._prune_bucket(bucket_key, ts)
        return len(self._events.get(bucket_key, []))

    def volume_in_window(self, bucket_key: str, now_epoch: Optional[float] = None) -> int:
        ts = now_epoch if now_epoch is not None else time.time()
        self._prune_bucket(bucket_key, ts)
        return sum(amt for _t, amt in self._events.get(bucket_key, []))

    def compute_burst_ratio(self, bucket_key: str, baseline_hourly: float, now_epoch: Optional[float] = None) -> float:
        count = self.count_in_window(bucket_key, now_epoch=now_epoch)
        denom = max(1.0, baseline_hourly)
        return round(count / denom, 3)

    def reset_bucket(self, bucket_key: str) -> None:
        self._events.pop(bucket_key, None)


class RiskScoringEngine:
    """Deterministic multi-factor fraud and credit risk engine for payment authorization."""

    HIGH_RISK_MCCS = frozenset({"5967", "7995", "6051", "4829", "5993"})
    SANCTIONED_COUNTRY_CODES = frozenset({"KP", "IR", "SY"})

    def __init__(
        self,
        velocity_tracker: Optional[VelocityTracker] = None,
        approve_threshold: float = 35.0,
        challenge_threshold: float = 65.0,
        reject_threshold: float = 85.0,
    ) -> None:
        self.velocity = velocity_tracker or VelocityTracker(window_seconds=3600)
        self.approve_threshold = approve_threshold
        self.challenge_threshold = challenge_threshold
        self.reject_threshold = reject_threshold
        self._blocked_bins: set[str] = set()
        self._blocked_devices: set[str] = set()

    def register_blocked_bin(self, card_bin: str) -> None:
        clean = card_bin.strip()[:8]
        if clean:
            self._blocked_bins.add(clean)

    def register_blocked_device(self, fingerprint: str) -> None:
        clean = fingerprint.strip()
        if clean:
            self._blocked_devices.add(clean)

    def evaluate_intent(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
        now_epoch: Optional[float] = None,
    ) -> RiskAssessment:
        signals: List[RiskSignal] = []
        ts = now_epoch if now_epoch is not None else time.time()

        self._check_hard_denylists(intent, merchant, signals)
        self._check_geo_mismatch(intent, merchant, signals)
        self._check_amount_anomalies(intent, merchant, signals)
        self._check_velocity_spikes(intent, signals, ts)
        self._check_merchant_health(merchant, signals)

        raw_score = sum(s.weight for s in signals)
        bounded_score = round(max(0.0, min(100.0, raw_score)), 2)
        verdict = self._map_score_to_verdict(bounded_score, signals)

        # Record event after scoring so self-observation does not double count
        self.velocity.record_event(f"cust:{intent.customer_id}", intent.amount.amount_minor, now_epoch=ts)
        self.velocity.record_event(f"dev:{intent.device_fingerprint}", intent.amount.amount_minor, now_epoch=ts)
        self.velocity.record_event(f"mer:{intent.merchant_id}", intent.amount.amount_minor, now_epoch=ts)

        return RiskAssessment(
            intent_id=intent.intent_id,
            score=bounded_score,
            verdict=verdict,
            signals=signals,
        )

    def _check_hard_denylists(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
        signals: List[RiskSignal],
    ) -> None:
        if not merchant.active:
            signals.append(RiskSignal("MERCHANT_INACTIVE", 100.0, "Merchant account is suspended", "critical"))
        if intent.card_bin[:6] in self._blocked_bins or intent.card_bin[:8] in self._blocked_bins:
            signals.append(RiskSignal("DENYLIST_BIN", 95.0, f"Card BIN {intent.card_bin[:6]} is blocklisted", "critical"))
        if intent.device_fingerprint in self._blocked_devices:
            signals.append(RiskSignal("DENYLIST_DEVICE", 90.0, "Device fingerprint flagged for prior fraud", "critical"))
        if intent.ip_country.upper() in self.SANCTIONED_COUNTRY_CODES:
            signals.append(RiskSignal("SANCTIONED_IP", 100.0, f"IP originates from restricted region {intent.ip_country}", "critical"))

    def _check_geo_mismatch(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
        signals: List[RiskSignal],
    ) -> None:
        card_c = intent.card_country.upper()
        ip_c = intent.ip_country.upper()
        mer_c = merchant.country_code.upper()
        if card_c and ip_c and card_c != ip_c:
            signals.append(
                RiskSignal(
                    "GEO_CARD_IP_MISMATCH",
                    22.5,
                    f"Card issuer country ({card_c}) differs from IP country ({ip_c})",
                    "medium",
                )
            )
        if card_c and mer_c and ip_c and len({card_c, ip_c, mer_c}) == 3:
            signals.append(
                RiskSignal(
                    "GEO_TRIANGLE_MISMATCH",
                    18.0,
                    f"Three-way country mismatch: card={card_c}, ip={ip_c}, merchant={mer_c}",
                    "high",
                )
            )

    def _check_amount_anomalies(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
        signals: List[RiskSignal],
    ) -> None:
        amt = intent.amount.amount_minor
        if amt <= 0:
            signals.append(RiskSignal("NON_POSITIVE_AMOUNT", 100.0, "Transaction amount must be positive", "critical"))
            return
        if amt > merchant.single_tx_limit_minor:
            ratio = amt / float(max(1, merchant.single_tx_limit_minor))
            weight = min(60.0, 30.0 + (ratio - 1.0) * 20.0)
            signals.append(
                RiskSignal(
                    "EXCEEDS_SINGLE_LIMIT",
                    round(weight, 2),
                    f"Amount exceeds merchant single-transaction cap by {(ratio - 1.0) * 100:.0f}%",
                    "high",
                )
            )
        if amt >= 100_000 and amt % 10_000 == 0:
            signals.append(
                RiskSignal(
                    "ROUND_HIGH_TICKET",
                    8.5,
                    "Exact round high-ticket amount pattern often seen in card testing",
                    "low",
                )
            )

    def _check_velocity_spikes(
        self,
        intent: PaymentIntent,
        signals: List[RiskSignal],
        now_epoch: float,
    ) -> None:
        cust_count = self.velocity.count_in_window(f"cust:{intent.customer_id}", now_epoch=now_epoch)
        dev_count = self.velocity.count_in_window(f"dev:{intent.device_fingerprint}", now_epoch=now_epoch)
        mer_vol = self.velocity.volume_in_window(f"mer:{intent.merchant_id}", now_epoch=now_epoch)

        if cust_count >= 5:
            signals.append(
                RiskSignal(
                    "CUSTOMER_VELOCITY_SPIKE",
                    min(40.0, 12.0 + cust_count * 4.0),
                    f"Customer triggered {cust_count} payment attempts within 1h window",
                    "high",
                )
            )
        if dev_count >= 8:
            signals.append(
                RiskSignal(
                    "DEVICE_CARD_TESTING",
                    min(50.0, 20.0 + dev_count * 3.5),
                    f"Device fingerprint observed across {dev_count} attempts in 1h",
                    "high",
                )
            )
        if mer_vol > 50_000_000:
            signals.append(
                RiskSignal(
                    "MERCHANT_HOURLY_SURGE",
                    14.0,
                    f"Merchant hourly volume surged to {mer_vol:,} minor units",
                    "medium",
                )
            )

    def _check_merchant_health(
        self,
        merchant: MerchantProfile,
        signals: List[RiskSignal],
    ) -> None:
        if merchant.mcc_code in self.HIGH_RISK_MCCS or merchant.high_risk_vertical:
            signals.append(
                RiskSignal(
                    "HIGH_RISK_MCC",
                    12.0,
                    f"Merchant operates in elevated-risk vertical (MCC {merchant.mcc_code})",
                    "medium",
                )
            )
        if merchant.chargeback_rate_bps >= 90:
            signals.append(
                RiskSignal(
                    "ELEVATED_CHARGEBACK_RATE",
                    24.0,
                    f"Merchant chargeback ratio ({merchant.chargeback_rate_bps / 100:.2f}%) nears scheme cap",
                    "high",
                )
            )

    def _map_score_to_verdict(self, score: float, signals: Sequence[RiskSignal]) -> RiskVerdict:
        if any(s.severity == "critical" for s in signals) or score >= self.reject_threshold:
            return RiskVerdict.REJECT
        if score >= self.challenge_threshold:
            return RiskVerdict.HOLD_REVIEW
        if score >= self.approve_threshold:
            return RiskVerdict.CHALLENGE
        return RiskVerdict.APPROVE


class DoubleEntryLedger:
    """In-memory balanced double-entry ledger enforcing zero-sum invariants per journal."""

    def __init__(self) -> None:
        self._entries: List[LedgerEntry] = []
        self._journals: Dict[str, List[LedgerEntry]] = {}
        self._balances: Dict[Tuple[str, CurrencyCode], int] = {}
        self._seq: int = 0

    def post_transfer(
        self,
        journal_id: str,
        debit_account: str,
        credit_account: str,
        money: Money,
        reference_id: str,
        memo: str = "",
    ) -> Tuple[LedgerEntry, LedgerEntry]:
        if not money.is_positive():
            raise ValueError("Transfer amount must be strictly positive")
        if debit_account == credit_account:
            raise ValueError("Debit and credit accounts must be distinct")

        debit_entry = self._append_entry(journal_id, debit_account, "debit", money, reference_id, memo)
        credit_entry = self._append_entry(journal_id, credit_account, "credit", money, reference_id, memo)
        self._assert_journal_balanced(journal_id)
        return (debit_entry, credit_entry)

    def post_multi_leg_journal(
        self,
        journal_id: str,
        legs: Sequence[Tuple[str, str, Money]],
        reference_id: str,
        memo: str = "",
    ) -> List[LedgerEntry]:
        if len(legs) < 2:
            raise ValueError("Multi-leg journal requires at least two legs")
        currencies = {m.currency for _acct, _dir, m in legs}
        if len(currencies) != 1:
            raise ValueError("All legs in a journal must share a single currency")

        debit_sum = sum(m.amount_minor for _a, d, m in legs if d == "debit")
        credit_sum = sum(m.amount_minor for _a, d, m in legs if d == "credit")
        if debit_sum != credit_sum:
            raise ValueError(f"Unbalanced journal {journal_id}: debit={debit_sum} != credit={credit_sum}")

        posted: List[LedgerEntry] = []
        for account_id, direction, money in legs:
            if direction not in {"debit", "credit"}:
                raise ValueError(f"Invalid ledger direction: {direction}")
            posted.append(self._append_entry(journal_id, account_id, direction, money, reference_id, memo))
        return posted

    def _append_entry(
        self,
        journal_id: str,
        account_id: str,
        direction: str,
        money: Money,
        reference_id: str,
        memo: str,
    ) -> LedgerEntry:
        self._seq += 1
        entry = LedgerEntry(
            entry_id=f"le_{self._seq:08d}",
            journal_id=journal_id,
            account_id=account_id,
            direction=direction,
            money=money,
            reference_id=reference_id,
            memo=memo,
        )
        self._entries.append(entry)
        self._journals.setdefault(journal_id, []).append(entry)
        key = (account_id, money.currency)
        delta = money.amount_minor if direction == "credit" else -money.amount_minor
        self._balances[key] = self._balances.get(key, 0) + delta
        return entry

    def _assert_journal_balanced(self, journal_id: str) -> None:
        legs = self._journals.get(journal_id, [])
        debit_total = sum(e.money.amount_minor for e in legs if e.direction == "debit")
        credit_total = sum(e.money.amount_minor for e in legs if e.direction == "credit")
        if debit_total != credit_total:
            raise RuntimeError(f"Ledger invariant violated for journal {journal_id}")

    def account_balance(self, account_id: str, currency: CurrencyCode) -> Money:
        minor = self._balances.get((account_id, currency), 0)
        return Money(minor, currency)

    def trial_balance(self, currency: CurrencyCode) -> int:
        return sum(val for (_acct, cur), val in self._balances.items() if cur == currency)

    def entries_for_reference(self, reference_id: str) -> List[LedgerEntry]:
        return [e for e in self._entries if e.reference_id == reference_id]


class FeeScheduleCalculator:
    """Computes interchange, scheme, processing, and rolling-reserve holdbacks."""

    DEFAULT_INTERCHANGE_BPS: Dict[str, int] = {
        "domestic_debit": 85,
        "domestic_credit": 175,
        "cross_border_credit": 265,
        "corporate_card": 295,
    }

    def __init__(self, platform_markup_bps: int = 35, fixed_per_tx_minor: int = 30) -> None:
        self.platform_markup_bps = platform_markup_bps
        self.fixed_per_tx_minor = fixed_per_tx_minor

    def classify_card_rail(self, intent: PaymentIntent, merchant: MerchantProfile) -> str:
        if intent.card_country.upper() != merchant.country_code.upper():
            return "cross_border_credit"
        if intent.card_bin.startswith(("4111", "4000")):
            return "domestic_debit"
        if intent.card_bin.startswith(("5555", "3782")):
            return "corporate_card"
        return "domestic_credit"

    def calculate_breakdown(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
    ) -> Dict[str, Money]:
        rail = self.classify_card_rail(intent, merchant)
        interchange_bps = self.DEFAULT_INTERCHANGE_BPS.get(rail, 175)
        interchange_fee = intent.amount.multiply_bps(interchange_bps)
        platform_var_fee = intent.amount.multiply_bps(self.platform_markup_bps)
        fixed_fee = Money(self.fixed_per_tx_minor, intent.amount.currency)
        total_fee = interchange_fee.add(platform_var_fee).add(fixed_fee)

        # Ensure fees never exceed gross principal
        if total_fee.amount_minor > intent.amount.amount_minor:
            total_fee = intent.amount

        reserve_hold = intent.amount.multiply_bps(merchant.reserve_rate_bps)
        net_payable = intent.amount.subtract(total_fee).subtract(reserve_hold)
        if net_payable.amount_minor < 0:
            net_payable = Money(0, intent.amount.currency)

        return {
            "gross": intent.amount,
            "interchange_fee": interchange_fee,
            "platform_fee": platform_var_fee.add(fixed_fee),
            "total_fee": total_fee,
            "reserve_hold": reserve_hold,
            "net_payable": net_payable,
        }


class SettlementBatchOrchestrator:
    """Coordinates end-to-end payment capture, fee splitting, reserve accounting, and payouts."""

    def __init__(
        self,
        risk_engine: RiskScoringEngine,
        ledger: DoubleEntryLedger,
        fee_calc: FeeScheduleCalculator,
    ) -> None:
        self.risk_engine = risk_engine
        self.ledger = ledger
        self.fee_calc = fee_calc
        self._intents: Dict[str, PaymentIntent] = {}
        self._idempotency_index: Dict[str, str] = {}
        self._assessments: Dict[str, RiskAssessment] = {}

    def submit_and_authorize(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
    ) -> Tuple[PaymentIntent, RiskAssessment]:
        if intent.idempotency_key in self._idempotency_index:
            existing_id = self._idempotency_index[intent.idempotency_key]
            return (self._intents[existing_id], self._assessments[existing_id])

        assessment = self.risk_engine.evaluate_intent(intent, merchant)
        if assessment.verdict == RiskVerdict.REJECT:
            intent.state = SettlementState.VOIDED
        else:
            intent.state = SettlementState.AUTHORIZED

        self._intents[intent.intent_id] = intent
        self._idempotency_index[intent.idempotency_key] = intent.intent_id
        self._assessments[intent.intent_id] = assessment
        return (intent, assessment)

    def capture_payment(
        self,
        intent_id: str,
        merchant: MerchantProfile,
    ) -> Dict[str, Money]:
        intent = self._intents.get(intent_id)
        if intent is None:
            raise KeyError(f"Unknown payment intent: {intent_id}")
        if intent.state != SettlementState.AUTHORIZED:
            raise ValueError(f"Cannot capture intent in state {intent.state}")

        breakdown = self.fee_calc.calculate_breakdown(intent, merchant)
        legs: List[Tuple[str, str, Money]] = [
            ("clearing:card_network", "debit", breakdown["gross"]),
            (f"merchant:{merchant.merchant_id}:payable", "credit", breakdown["net_payable"]),
        ]
        if breakdown["total_fee"].is_positive():
            legs.append(("revenue:processing_fees", "credit", breakdown["total_fee"]))
        if breakdown["reserve_hold"].is_positive():
            legs.append((f"merchant:{merchant.merchant_id}:reserve", "credit", breakdown["reserve_hold"]))

        # Adjust rounding dust if any
        credit_sum = sum(m.amount_minor for _a, d, m in legs if d == "credit")
        diff = breakdown["gross"].amount_minor - credit_sum
        if diff > 0:
            legs.append(("revenue:rounding_dust", "credit", Money(diff, intent.amount.currency)))

        self.ledger.post_multi_leg_journal(
            journal_id=f"cap_{intent.intent_id}",
            legs=legs,
            reference_id=intent.intent_id,
            memo=f"Capture payment {intent.intent_id} for {merchant.merchant_id}",
        )
        intent.state = SettlementState.CAPTURED
        return breakdown

    def issue_refund(
        self,
        intent_id: str,
        merchant: MerchantProfile,
        refund_amount: Optional[Money] = None,
    ) -> Money:
        intent = self._intents.get(intent_id)
        if intent is None:
            raise KeyError(f"Unknown payment intent: {intent_id}")
        if intent.state not in {SettlementState.CAPTURED, SettlementState.SETTLED}:
            raise ValueError(f"Intent {intent_id} cannot be refunded from state {intent.state}")

        amount = refund_amount or intent.amount
        if amount.amount_minor > intent.amount.amount_minor:
            raise ValueError("Refund exceeds original captured principal")

        self.ledger.post_transfer(
            journal_id=f"ref_{intent.intent_id}_{int(time.time())}",
            debit_account=f"merchant:{merchant.merchant_id}:payable",
            credit_account="clearing:card_network",
            money=amount,
            reference_id=intent.intent_id,
            memo=f"Refund for {intent.intent_id}",
        )
        intent.state = SettlementState.REFUNDED
        return amount

    def release_merchant_payout(
        self,
        merchant: MerchantProfile,
        currency: CurrencyCode,
    ) -> Optional[Money]:
        payable_acct = f"merchant:{merchant.merchant_id}:payable"
        balance = self.ledger.account_balance(payable_acct, currency)
        if not balance.is_positive():
            return None

        self.ledger.post_transfer(
            journal_id=f"pay_{merchant.merchant_id}_{currency.value}_{int(time.time())}",
            debit_account=payable_acct,
            credit_account=f"bank:ach_outbound:{currency.value}",
            money=balance,
            reference_id=f"payout:{merchant.merchant_id}",
            memo=f"Scheduled payout to {merchant.legal_name}",
        )
        for intent in self._intents.values():
            if intent.merchant_id == merchant.merchant_id and intent.state == SettlementState.CAPTURED:
                if intent.amount.currency == currency:
                    intent.state = SettlementState.SETTLED
        return balance

    def reconcile_against_acquirer_file(
        self,
        acquirer_records: Sequence[Dict[str, Any]],
    ) -> List[ReconciliationDiscrepancy]:
        discrepancies: List[ReconciliationDiscrepancy] = []
        seen_ids: set[str] = set()

        for row in acquirer_records:
            iid = str(row.get("intent_id") or "")
            settled_minor = int(row.get("settled_minor") or 0)
            cur = CurrencyCode(str(row.get("currency") or "USD"))
            seen_ids.add(iid)

            intent = self._intents.get(iid)
            if intent is None:
                discrepancies.append(
                    ReconciliationDiscrepancy(
                        intent_id=iid,
                        expected_minor=0,
                        actual_minor=settled_minor,
                        currency=cur,
                        discrepancy_type="UNMATCHED_ACQUIRER_ROW",
                        notes="Acquirer reported settlement for unknown internal intent",
                    )
                )
                continue

            if intent.amount.amount_minor != settled_minor:
                discrepancies.append(
                    ReconciliationDiscrepancy(
                        intent_id=iid,
                        expected_minor=intent.amount.amount_minor,
                        actual_minor=settled_minor,
                        currency=cur,
                        discrepancy_type="AMOUNT_MISMATCH",
                        notes=f"Internal principal {intent.amount.amount_minor} != acquirer {settled_minor}",
                    )
                )

        for iid, intent in self._intents.items():
            if intent.state in {SettlementState.CAPTURED, SettlementState.SETTLED} and iid not in seen_ids:
                discrepancies.append(
                    ReconciliationDiscrepancy(
                        intent_id=iid,
                        expected_minor=intent.amount.amount_minor,
                        actual_minor=0,
                        currency=intent.amount.currency,
                        discrepancy_type="MISSING_FROM_ACQUIRER_FILE",
                        notes="Captured payment absent from acquirer settlement batch",
                    )
                )

        return discrepancies


class FxConversionDesk:
    """Deterministic multi-currency FX quoting and spread calculation utility."""

    BASE_USD_RATES: Dict[CurrencyCode, Decimal] = {
        CurrencyCode.USD: Decimal("1.0000"),
        CurrencyCode.EUR: Decimal("0.9180"),
        CurrencyCode.GBP: Decimal("0.7850"),
        CurrencyCode.JPY: Decimal("149.2500"),
        CurrencyCode.SGD: Decimal("1.3340"),
        CurrencyCode.CAD: Decimal("1.3610"),
    }

    def __init__(self, spread_bps: int = 45) -> None:
        self.spread_bps = max(0, spread_bps)

    def quote_rate(self, source: CurrencyCode, target: CurrencyCode) -> Decimal:
        if source == target:
            return Decimal("1.000000")
        src_per_usd = self.BASE_USD_RATES[source]
        tgt_per_usd = self.BASE_USD_RATES[target]
        mid_rate = tgt_per_usd / src_per_usd
        spread_multiplier = Decimal("1") - (Decimal(self.spread_bps) / Decimal(10_000))
        return (mid_rate * spread_multiplier).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

    def convert(self, money: Money, target: CurrencyCode) -> Money:
        if money.currency == target:
            return money
        rate = self.quote_rate(money.currency, target)
        src_major = money.to_decimal()
        tgt_major = src_major * rate
        factor = Decimal("1") if target == CurrencyCode.JPY else Decimal("100")
        tgt_minor = int((tgt_major * factor).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return Money(tgt_minor, target)


def compute_chargeback_zscore(
    observed_bps: float,
    cohort_mean_bps: float,
    cohort_std_bps: float,
) -> float:
    """Return standardized z-score for merchant chargeback rate against peer cohort."""
    if cohort_std_bps <= 0.0:
        return 0.0
    return round((observed_bps - cohort_mean_bps) / cohort_std_bps, 3)


def compute_rolling_reserve_schedule(
    daily_captures_minor: Sequence[int],
    reserve_bps: int,
    hold_days: int = 90,
) -> List[int]:
    """Simulate daily rolling reserve balance curve across a capture volume series."""
    if hold_days <= 0 or reserve_bps <= 0:
        return [0 for _ in daily_captures_minor]
    held_per_day = [int(round(amt * (reserve_bps / 10_000.0))) for amt in daily_captures_minor]
    running = 0
    balances: List[int] = []
    for day_idx, hold_amt in enumerate(held_per_day):
        running += hold_amt
        if day_idx >= hold_days:
            running -= held_per_day[day_idx - hold_days]
        balances.append(max(0, running))
    return balances


def estimate_settlement_var(
    daily_volumes: Sequence[float],
    confidence_z: float = 2.326,
    horizon_days: int = 5,
) -> float:
    """Estimate Value-at-Risk (VaR) credit exposure for unsettled merchant volume."""
    if len(daily_volumes) < 2:
        return 0.0
    mean_v = sum(daily_volumes) / len(daily_volumes)
    variance = sum((v - mean_v) ** 2 for v in daily_volumes) / (len(daily_volumes) - 1)
    std_v = math.sqrt(max(0.0, variance))
    return round((mean_v * horizon_days) + confidence_z * std_v * math.sqrt(horizon_days), 2)


async def reconcile_settlement_batch_async(
    orchestrator: SettlementBatchOrchestrator,
    acquirer_batches: Iterable[Sequence[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Async entrypoint aggregating reconciliation results across multiple acquirer feeds."""
    all_discrepancies: List[ReconciliationDiscrepancy] = []
    batch_count = 0
    for batch in acquirer_batches:
        batch_count += 1
        all_discrepancies.extend(orchestrator.reconcile_against_acquirer_file(batch))

    total_variance = sum(abs(d.expected_minor - d.actual_minor) for d in all_discrepancies)
    return {
        "batches_processed": batch_count,
        "discrepancy_count": len(all_discrepancies),
        "total_abs_variance_minor": total_variance,
        "clean": len(all_discrepancies) == 0,
    }


def format_audit_digest(
    merchant: MerchantProfile,
    ledger: DoubleEntryLedger,
    currency: CurrencyCode,
) -> str:
    """Build a human-readable compliance snapshot for a single merchant account."""
    payable = ledger.account_balance(f"merchant:{merchant.merchant_id}:payable", currency)
    reserve = ledger.account_balance(f"merchant:{merchant.merchant_id}:reserve", currency)
    trial = ledger.trial_balance(currency)
    lines = [
        f"Merchant: {merchant.legal_name} ({merchant.merchant_id})",
        f"Status:   {'ACTIVE' if merchant.active else 'SUSPENDED'} | MCC {merchant.mcc_code}",
        f"Payable:  {payable.to_decimal()} {currency.value}",
        f"Reserve:  {reserve.to_decimal()} {currency.value}",
        f"TrialBal: {trial} minor units ({'BALANCED' if trial == 0 else 'IMBALANCED'})",
    ]
    return "\n".join(lines)


class DisputeCaseManager:
    """Tracks cardholder chargeback representment lifecycles and evidence deadlines."""

    EVIDENCE_WINDOWS_DAYS: Dict[str, int] = {
        "fraudulent": 14,
        "product_not_received": 21,
        "duplicate": 14,
        "subscription_canceled": 18,
        "credit_not_processed": 15,
    }

    def __init__(self, ledger: DoubleEntryLedger) -> None:
        self.ledger = ledger
        self._cases: Dict[str, Dict[str, Any]] = {}

    def open_dispute(
        self,
        dispute_id: str,
        intent: PaymentIntent,
        reason_code: str,
        fee_minor: int = 1500,
    ) -> Dict[str, Any]:
        window_days = self.EVIDENCE_WINDOWS_DAYS.get(reason_code, 14)
        deadline_epoch = time.time() + window_days * 86_400
        dispute_fee = Money(fee_minor, intent.amount.currency)

        self.ledger.post_transfer(
            journal_id=f"dsp_{dispute_id}",
            debit_account=f"merchant:{intent.merchant_id}:payable",
            credit_account="clearing:dispute_escrow",
            money=intent.amount,
            reference_id=intent.intent_id,
            memo=f"Dispute hold {dispute_id} ({reason_code})",
        )
        if dispute_fee.is_positive():
            self.ledger.post_transfer(
                journal_id=f"dsp_fee_{dispute_id}",
                debit_account=f"merchant:{intent.merchant_id}:payable",
                credit_account="revenue:dispute_fees",
                money=dispute_fee,
                reference_id=intent.intent_id,
                memo=f"Dispute administrative fee {dispute_id}",
            )

        record = {
            "dispute_id": dispute_id,
            "intent_id": intent.intent_id,
            "merchant_id": intent.merchant_id,
            "amount_minor": intent.amount.amount_minor,
            "currency": intent.amount.currency.value,
            "reason_code": reason_code,
            "deadline_epoch": deadline_epoch,
            "evidence_submitted": False,
            "status": "needs_response",
        }
        self._cases[dispute_id] = record
        intent.state = SettlementState.DISPUTED
        return record

    def submit_representment_evidence(
        self,
        dispute_id: str,
        evidence_bundle: Dict[str, str],
    ) -> Dict[str, Any]:
        case = self._cases.get(dispute_id)
        if case is None:
            raise KeyError(f"Unknown dispute_id: {dispute_id}")
        if case["status"] != "needs_response":
            raise ValueError(f"Dispute {dispute_id} is not open for evidence submission")
        if not evidence_bundle:
            raise ValueError("Evidence bundle cannot be empty")
        case["evidence_submitted"] = True
        case["evidence_keys"] = sorted(evidence_bundle.keys())
        case["status"] = "under_review"
        return case

    def resolve_dispute(self, dispute_id: str, merchant_won: bool) -> Dict[str, Any]:
        case = self._cases.get(dispute_id)
        if case is None:
            raise KeyError(f"Unknown dispute_id: {dispute_id}")
        cur = CurrencyCode(case["currency"])
        amt = Money(int(case["amount_minor"]), cur)

        if merchant_won:
            self.ledger.post_transfer(
                journal_id=f"dsp_win_{dispute_id}",
                debit_account="clearing:dispute_escrow",
                credit_account=f"merchant:{case['merchant_id']}:payable",
                money=amt,
                reference_id=case["intent_id"],
                memo=f"Dispute won {dispute_id}",
            )
            case["status"] = "won"
        else:
            self.ledger.post_transfer(
                journal_id=f"dsp_loss_{dispute_id}",
                debit_account="clearing:dispute_escrow",
                credit_account="clearing:card_network",
                money=amt,
                reference_id=case["intent_id"],
                memo=f"Dispute lost {dispute_id}",
            )
            case["status"] = "lost"
        return case

    def list_overdue_cases(self, now_epoch: Optional[float] = None) -> List[Dict[str, Any]]:
        ts = now_epoch if now_epoch is not None else time.time()
        return [
            c
            for c in self._cases.values()
            if c["status"] == "needs_response" and float(c["deadline_epoch"]) < ts
        ]


class PayoutRoutingPlanner:
    """Selects optimal settlement rails (ACH, SEPA, Faster Payments, Wire) based on amount and SLA."""

    RAIL_SPECS: Dict[str, Dict[str, Any]] = {
        "ACH_STANDARD": {"currencies": {"USD"}, "max_minor": 100_000_000, "fee_minor": 25, "eta_hours": 48},
        "FEDNOW_INSTANT": {"currencies": {"USD"}, "max_minor": 50_000_000, "fee_minor": 150, "eta_hours": 1},
        "SEPA_INSTANT": {"currencies": {"EUR"}, "max_minor": 10_000_000, "fee_minor": 60, "eta_hours": 1},
        "SEPA_CORE": {"currencies": {"EUR"}, "max_minor": 500_000_000, "fee_minor": 20, "eta_hours": 24},
        "FASTER_PAYMENTS": {"currencies": {"GBP"}, "max_minor": 100_000_000, "fee_minor": 40, "eta_hours": 2},
        "SWIFT_WIRE": {"currencies": {"USD", "EUR", "GBP", "JPY", "SGD", "CAD"}, "max_minor": 10_000_000_000, "fee_minor": 2500, "eta_hours": 72},
    }

    def choose_rail(
        self,
        amount: Money,
        merchant: MerchantProfile,
        prefer_instant: bool = False,
    ) -> Tuple[str, Dict[str, Any]]:
        eligible: List[Tuple[str, Dict[str, Any]]] = []
        for rail_name, spec in self.RAIL_SPECS.items():
            if amount.currency.value not in spec["currencies"]:
                continue
            if amount.amount_minor > spec["max_minor"]:
                continue
            if prefer_instant and spec["eta_hours"] <= 2 and not merchant.is_eligible_for_instant_payout():
                continue
            eligible.append((rail_name, spec))

        if not eligible:
            return ("SWIFT_WIRE", self.RAIL_SPECS["SWIFT_WIRE"])

        if prefer_instant:
            eligible.sort(key=lambda item: (item[1]["eta_hours"], item[1]["fee_minor"]))
        else:
            eligible.sort(key=lambda item: (item[1]["fee_minor"], item[1]["eta_hours"]))
        return eligible[0]

    def estimate_batch_fees(
        self,
        payouts: Sequence[Tuple[Money, MerchantProfile]],
        prefer_instant: bool = False,
    ) -> Dict[str, int]:
        totals: Dict[str, int] = {}
        for amount, merchant in payouts:
            rail, spec = self.choose_rail(amount, merchant, prefer_instant=prefer_instant)
            totals[rail] = totals.get(rail, 0) + int(spec["fee_minor"])
        return totals


class ComplianceAuditTrail:
    """Append-only tamper-evident hash chain for regulatory settlement audit logging."""

    def __init__(self, genesis_seed: str = "hardfence-ledger-genesis-v1") -> None:
        self._head_hash = hashlib.sha256(genesis_seed.encode("utf-8")).hexdigest()
        self._records: List[Dict[str, Any]] = []

    def append_event(self, actor: str, action: str, entity_id: str, payload_summary: str) -> Dict[str, Any]:
        seq = len(self._records) + 1
        prev_hash = self._head_hash
        body = f"{seq}|{prev_hash}|{actor}|{action}|{entity_id}|{payload_summary}"
        entry_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        record = {
            "seq": seq,
            "prev_hash": prev_hash,
            "hash": entry_hash,
            "actor": actor,
            "action": action,
            "entity_id": entity_id,
            "payload_summary": payload_summary,
        }
        self._records.append(record)
        self._head_hash = entry_hash
        return record

    def verify_integrity(self) -> Tuple[bool, Optional[int]]:
        if not self._records:
            return (True, None)
        expected_prev = self._records[0]["prev_hash"]
        for rec in self._records:
            if rec["prev_hash"] != expected_prev:
                return (False, int(rec["seq"]))
            body = (
                f"{rec['seq']}|{rec['prev_hash']}|{rec['actor']}|"
                f"{rec['action']}|{rec['entity_id']}|{rec['payload_summary']}"
            )
            computed = hashlib.sha256(body.encode("utf-8")).hexdigest()
            if computed != rec["hash"]:
                return (False, int(rec["seq"]))
            expected_prev = computed
        return (True, None)

    def tail(self, limit: int = 10) -> List[Dict[str, Any]]:
        return list(self._records[-max(1, limit) :])


class IdempotencyCacheStore:
    """Bounded TTL store preventing duplicate payment mutations under network retries."""

    def __init__(self, ttl_seconds: int = 86_400, max_entries: int = 10_000) -> None:
        self.ttl_seconds = max(60, ttl_seconds)
        self.max_entries = max(100, max_entries)
        self._store: Dict[str, Tuple[float, Dict[str, Any]]] = {}

    def get(self, key: str, now_epoch: Optional[float] = None) -> Optional[Dict[str, Any]]:
        ts = now_epoch if now_epoch is not None else time.time()
        hit = self._store.get(key)
        if hit is None:
            return None
        expires_at, value = hit
        if ts > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def put(self, key: str, response: Dict[str, Any], now_epoch: Optional[float] = None) -> None:
        ts = now_epoch if now_epoch is not None else time.time()
        if len(self._store) >= self.max_entries:
            self._evict_expired(ts)
        if len(self._store) >= self.max_entries:
            oldest_key = min(self._store.items(), key=lambda kv: kv[1][0])[0]
            self._store.pop(oldest_key, None)
        self._store[key] = (ts + self.ttl_seconds, dict(response))

    def _evict_expired(self, now_epoch: float) -> int:
        expired = [k for k, (exp, _v) in self._store.items() if now_epoch > exp]
        for k in expired:
            self._store.pop(k, None)
        return len(expired)


class SchemeComplianceValidator:
    """Validates card-network authorization fields, descriptor rules, and 3DS requirements."""

    ALLOWED_DESCRIPTOR_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 *.-")

    def validate_descriptor(self, descriptor: str) -> Tuple[bool, str]:
        cleaned = (descriptor or "").strip()
        if len(cleaned) < 5 or len(cleaned) > 22:
            return (False, "Statement descriptor must be between 5 and 22 characters")
        if any(ch not in self.ALLOWED_DESCRIPTOR_CHARS for ch in cleaned):
            return (False, "Statement descriptor contains disallowed punctuation characters")
        return (True, "ok")

    def requires_strong_customer_auth(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
    ) -> bool:
        eea_countries = {"FR", "DE", "ES", "IT", "NL", "IE", "BE", "AT", "FI", "PT", "SE", "PL"}
        in_eea = intent.card_country.upper() in eea_countries and merchant.country_code.upper() in eea_countries
        if not in_eea:
            return False
        # Low-value exemption under EUR 30 equivalent (3000 minor units)
        if intent.amount.currency == CurrencyCode.EUR and intent.amount.amount_minor < 3000:
            return False
        return True

    def audit_payment_intent(
        self,
        intent: PaymentIntent,
        merchant: MerchantProfile,
        statement_descriptor: str,
    ) -> List[str]:
        issues: List[str] = []
        ok_desc, desc_msg = self.validate_descriptor(statement_descriptor)
        if not ok_desc:
            issues.append(desc_msg)
        if len(intent.card_bin) < 6 or not intent.card_bin[:6].isdigit():
            issues.append("Card BIN must begin with at least 6 numeric digits")
        if not intent.idempotency_key or len(intent.idempotency_key) < 8:
            issues.append("Idempotency key must be at least 8 characters long")
        if not intent.amount.is_positive():
            issues.append("Payment intent amount must be strictly positive")
        if self.requires_strong_customer_auth(intent, merchant) and intent.metadata.get("threeds_status") != "authenticated":
            issues.append("EEA Strong Customer Authentication (3DS2) is required before capture")
        return issues


class WebhookDeliveryScheduler:
    """Computes exponential jittered retry schedules and dead-letter routing for merchant webhooks."""

    def __init__(self, max_attempts: int = 8, base_delay_seconds: int = 15, max_delay_seconds: int = 21_600) -> None:
        self.max_attempts = max(1, max_attempts)
        self.base_delay_seconds = max(1, base_delay_seconds)
        self.max_delay_seconds = max(base_delay_seconds, max_delay_seconds)

    def next_retry_delay(self, attempt_number: int, event_id: str) -> Optional[int]:
        if attempt_number >= self.max_attempts:
            return None
        raw_delay = min(self.max_delay_seconds, self.base_delay_seconds * (2 ** max(0, attempt_number)))
        # Deterministic pseudo-jitter in [-10%, +10%] derived from event_id hash
        digest = int(hashlib.sha256(f"{event_id}:{attempt_number}".encode("utf-8")).hexdigest()[:8], 16)
        jitter_ratio = ((digest % 2001) - 1000) / 10_000.0
        return max(1, int(round(raw_delay * (1.0 + jitter_ratio))))

    def build_retry_plan(self, event_id: str, start_epoch: float) -> List[Dict[str, Any]]:
        plan: List[Dict[str, Any]] = []
        cursor = start_epoch
        for attempt in range(self.max_attempts):
            delay = self.next_retry_delay(attempt, event_id)
            if delay is None:
                break
            cursor += delay
            plan.append(
                {
                    "attempt": attempt + 1,
                    "delay_seconds": delay,
                    "scheduled_epoch": round(cursor, 2),
                    "dead_letter_after": attempt + 1 == self.max_attempts,
                }
            )
        return plan


class LiquidityForecastModel:
    """Projects net settlement cashflow obligations across currencies and payout windows."""

    def __init__(self, fx_desk: Optional[FxConversionDesk] = None) -> None:
        self.fx_desk = fx_desk or FxConversionDesk()

    def project_net_obligations_usd(
        self,
        pending_captures: Sequence[Tuple[Money, MerchantProfile]],
        fee_calc: FeeScheduleCalculator,
    ) -> Dict[str, Any]:
        gross_usd = 0
        payable_usd = 0
        reserve_usd = 0
        fee_usd = 0

        for money, merchant in pending_captures:
            dummy_intent = PaymentIntent(
                intent_id="forecast",
                merchant_id=merchant.merchant_id,
                customer_id="forecast",
                amount=money,
                card_bin="424242",
                card_country=merchant.country_code,
                ip_country=merchant.country_code,
                device_fingerprint="forecast",
                idempotency_key="forecast-key-0001",
            )
            bd = fee_calc.calculate_breakdown(dummy_intent, merchant)
            gross_usd += self.fx_desk.convert(bd["gross"], CurrencyCode.USD).amount_minor
            payable_usd += self.fx_desk.convert(bd["net_payable"], CurrencyCode.USD).amount_minor
            reserve_usd += self.fx_desk.convert(bd["reserve_hold"], CurrencyCode.USD).amount_minor
            fee_usd += self.fx_desk.convert(bd["total_fee"], CurrencyCode.USD).amount_minor

        return {
            "gross_usd": str(Money(gross_usd, CurrencyCode.USD).to_decimal()),
            "merchant_payable_usd": str(Money(payable_usd, CurrencyCode.USD).to_decimal()),
            "reserve_held_usd": str(Money(reserve_usd, CurrencyCode.USD).to_decimal()),
            "fee_revenue_usd": str(Money(fee_usd, CurrencyCode.USD).to_decimal()),
            "coverage_ratio": round((payable_usd + reserve_usd) / float(max(1, gross_usd)), 4),
        }


class BatchChecksumManifest:
    """Generates and verifies deterministic SHA-256 settlement file manifests for banking SFTP."""

    def build_manifest(self, batch_id: str, rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        hasher = hashlib.sha256()
        total_minor = 0
        for idx, row in enumerate(rows):
            iid = str(row.get("intent_id") or "")
            amt = int(row.get("settled_minor") or 0)
            cur = str(row.get("currency") or "USD")
            total_minor += amt
            canonical = f"{idx}|{iid}|{amt}|{cur}\n"
            hasher.update(canonical.encode("utf-8"))
        return {
            "batch_id": batch_id,
            "row_count": len(rows),
            "control_total_minor": total_minor,
            "sha256": hasher.hexdigest(),
        }

    def verify_manifest(self, manifest: Dict[str, Any], rows: Sequence[Dict[str, Any]]) -> bool:
        recomputed = self.build_manifest(str(manifest.get("batch_id") or ""), rows)
        return (
            recomputed["row_count"] == manifest.get("row_count")
            and recomputed["control_total_minor"] == manifest.get("control_total_minor")
            and recomputed["sha256"] == manifest.get("sha256")
        )


def build_settlement_summary_report(
    merchants: Sequence[MerchantProfile],
    ledger: DoubleEntryLedger,
    currency: CurrencyCode = CurrencyCode.USD,
) -> Dict[str, Any]:
    """Produce an executive reconciliation snapshot across all active merchants."""
    active_count = 0
    total_payable_minor = 0
    total_reserve_minor = 0
    merchant_rows: List[Dict[str, Any]] = []

    for merchant in merchants:
        if merchant.active:
            active_count += 1
        payable = ledger.account_balance(f"merchant:{merchant.merchant_id}:payable", currency)
        reserve = ledger.account_balance(f"merchant:{merchant.merchant_id}:reserve", currency)
        total_payable_minor += payable.amount_minor
        total_reserve_minor += reserve.amount_minor
        merchant_rows.append(
            {
                "merchant_id": merchant.merchant_id,
                "legal_name": merchant.legal_name,
                "payable": str(payable.to_decimal()),
                "reserve": str(reserve.to_decimal()),
                "instant_eligible": merchant.is_eligible_for_instant_payout(),
            }
        )

    return {
        "currency": currency.value,
        "merchant_count": len(merchants),
        "active_merchants": active_count,
        "total_payable": str(Money(total_payable_minor, currency).to_decimal()),
        "total_reserve": str(Money(total_reserve_minor, currency).to_decimal()),
        "trial_balance_minor": ledger.trial_balance(currency),
        "merchants": merchant_rows,
    }
