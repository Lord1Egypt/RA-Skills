"""Who confirmed which targets, until when, and whether the AI may read the results."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime
from ipaddress import ip_network

from kudo.command import network
from kudo.targets import Scope, shown


class ApprovalError(ValueError):
    """The approval does not cover this scan."""


def fingerprint(scope: Scope) -> str:
    """The same for the same targets, exclusions and viewpoint, in any order. DNS answers are not part of it."""
    values = {
        rule: sorted({row.value for row in scope.rows if row.rule == rule and row.value})
        for rule in ("include", "exclude")
    }
    return hashlib.sha256(json.dumps([scope.viewpoint, values], sort_keys=True).encode()).hexdigest()


def check_network(used: str | None) -> None:
    """Behind a VPN, the same address can be another computer than the one that the user has approved."""
    if used is not None and used != network():
        was, now = (f"the network {shown(name)}" if name else "the ordinary network" for name in (used, network()))
        raise ApprovalError(f"The targets were approved for {was}, but this command uses {now}. Use the same one.")


@dataclass(frozen=True)
class Approval:
    engagement: str
    scope_revision: str
    scope_sha256: str
    viewpoint: str
    networks: list[str]  # everything that may be scanned
    addresses: dict[str, list[str]]  # for each name that may be scanned, the addresses that the engineer saw
    excluded_names: dict[str, list[str]]  # for each excluded name, its addresses at that time
    confirmed_by: str
    confirmed_at: str
    valid_until: str
    ai_review_allowed: bool
    delete_after: str = ""  # the date agreed with the client. Empty: none was given
    accepted: list[str] = field(default_factory=list)  # doubts that the engineer looked at and accepted
    network: str | None = None  # of Docker, "" for the ordinary one. None: an earlier version has not saved it

    @classmethod
    def give(
        cls, scope: Scope, engagement: str, revision: str, by: str, until: date, ai_review: bool, delete_after: str = ""
    ) -> Approval:
        names, excluded = (
            {row.value: row.addresses for row in scope.rows if row.is_name and row.outcome == outcome}
            for outcome in ("assigned", "exclusion")
        )
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        return cls(
            engagement,
            revision,
            fingerprint(scope),
            scope.viewpoint,
            [str(n) for n in scope.networks()],
            names,
            excluded,
            by,
            now,
            until.isoformat(),
            ai_review,
            delete_after,
            list(scope.doubts),
            network(),
        )

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False) + "\n"

    @classmethod
    def from_json(cls, text: str) -> Approval:
        try:
            data = json.loads(text)
            approval = cls(**data)
            date.fromisoformat(approval.valid_until)
            texts = [getattr(approval, name) for name, kind in cls.__annotations__.items() if kind == "str"]
            lists = [approval.networks, *approval.addresses.values(), *approval.excluded_names.values()]
            right = isinstance(approval.accepted, list) and isinstance(approval.ai_review_allowed, bool)
            right = right and isinstance(approval.network, str | None)
            if not right or not all(isinstance(value, str) for value in [*texts, *approval.accepted]):
                raise TypeError
            for value in [value for some in lists for value in some]:
                ip_network(value)
        except (ValueError, TypeError, AttributeError):
            raise ApprovalError("The file is not an approval that kudo has saved.") from None
        return approval

    def check_network(self) -> None:
        check_network(self.network)

    def check(self, scope: Scope, engagement: str, today: date) -> None:
        """Raises an error if the scan is not covered. Entries that changed since the approval are held."""
        if engagement != self.engagement:
            raise ApprovalError(f"The approval is for the engagement {self.engagement}.")
        if today > date.fromisoformat(self.valid_until):
            raise ApprovalError(f"The approval ended on {self.valid_until}.")
        if fingerprint(scope) != self.scope_sha256:
            raise ApprovalError("The target list is not the one that was approved.")
        approved = [ip_network(network) for network in self.networks]
        for row in scope.rows:
            if row.outcome != "assigned":
                continue
            new = [address for address in row.addresses if address not in self.addresses.get(row.value, [])]
            if row.is_name and row.value in self.addresses and new:
                row.settle("held", f"points to {new[0]} since the approval")
            elif (row.is_name and row.value not in self.addresses) or not all(
                any(part.version == network.version and part.subnet_of(network) for network in approved)
                for part in scope.parts_of(row)
            ):
                row.settle("held", "was not scanned under this approval. Confirm the list again")
        scope.find_blockers()
