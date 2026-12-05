"""Statement lines and open items. Identifiers are codes only: no names, no account numbers."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum

from recon.money import money


class ItemKind(str, Enum):
    INVOICE = "invoice"   # money we expect to receive (positive on the statement)
    BILL = "bill"         # money we expect to pay (negative on the statement)


@dataclass(frozen=True)
class StatementLine:
    id: str               # e.g. "BL-00042"
    value_date: date
    amount: Decimal       # signed: deposits positive, withdrawals negative
    currency: str
    reference: str = ""   # free text from the bank, e.g. "PMT INV-0042"

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", money(self.amount, self.currency))


@dataclass(frozen=True)
class OpenItem:
    id: str               # e.g. "INV-0042", "BILL-0007"
    kind: ItemKind
    due_date: date
    amount: Decimal       # signed the same way as the statement
    currency: str
    counterparty: str = ""  # a code such as "CP-017", never a name

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", money(self.amount, self.currency))
        if self.kind is ItemKind.INVOICE and self.amount <= 0:
            raise ValueError(f"{self.id}: an invoice must be positive")
        if self.kind is ItemKind.BILL and self.amount >= 0:
            raise ValueError(f"{self.id}: a bill must be negative")


class MatchStatus(str, Enum):
    AUTO = "auto"         # certain: safe to post without review
    REVIEW = "review"     # plausible but not certain


@dataclass(frozen=True)
class Match:
    line_id: str
    item_ids: tuple[str, ...]
    score: float
    status: MatchStatus
    reason: str


@dataclass
class MatchResult:
    matches: list[Match] = field(default_factory=list)
    unmatched_lines: list[str] = field(default_factory=list)
    unmatched_items: list[str] = field(default_factory=list)

    def auto(self) -> list[Match]:
        return [m for m in self.matches if m.status is MatchStatus.AUTO]
