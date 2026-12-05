"""Seeded test data with known answers. Codes and amounts only."""
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from recon.model import ItemKind, OpenItem, StatementLine


@dataclass
class Generated:
    lines: list[StatementLine]
    items: list[OpenItem]
    truth: dict[str, tuple[str, ...]]   # line id -> item ids it settles


def generate(n_items: int = 200, seed: int = 1, many_to_one_share: float = 0.0) -> Generated:
    rng = random.Random(seed)
    start = date(2026, 1, 1)
    items: list[OpenItem] = []
    for i in range(n_items):
        kind = ItemKind.INVOICE if rng.random() < 0.7 else ItemKind.BILL
        cents = rng.randrange(1_000, 5_000_000)
        amt = Decimal(cents).scaleb(-2) * (1 if kind is ItemKind.INVOICE else -1)
        prefix = "INV" if kind is ItemKind.INVOICE else "BILL"
        items.append(OpenItem(f"{prefix}-{i:05d}", kind, start + timedelta(days=rng.randrange(60)),
                              amt, "USD", f"CP-{rng.randrange(1, 300):03d}"))
    lines: list[StatementLine] = []
    truth: dict[str, tuple[str, ...]] = {}
    pool = items[:]
    rng.shuffle(pool)
    n = 0
    while pool:
        if many_to_one_share and len(pool) >= 3 and rng.random() < many_to_one_share:
            k = rng.randint(2, 4)
            group = [it for it in pool[:k] if it.kind is pool[0].kind][:k]
            if len(group) < 2:
                group = [pool[0]]
        else:
            group = [pool[0]]
        for it in group:
            pool.remove(it)
        total = sum((it.amount for it in group), Decimal("0"))
        when = max(it.due_date for it in group) + timedelta(days=rng.randrange(-3, 6))
        ref = "PMT " + " ".join(it.id for it in group) if rng.random() < 0.6 else "DEPOSIT" if total > 0 else "PAYMENT"
        lid = f"BL-{n:05d}"
        lines.append(StatementLine(lid, when, total, "USD", ref))
        truth[lid] = tuple(sorted(it.id for it in group))
        n += 1
    return Generated(lines, items, truth)


def evaluate(gen: Generated, result) -> dict:
    auto = result.auto()
    wrong_auto = sum(1 for m in auto if tuple(sorted(m.item_ids)) != gen.truth[m.line_id])
    correct = sum(1 for m in result.matches if tuple(sorted(m.item_ids)) == gen.truth[m.line_id])
    return {"lines": len(gen.lines), "matched": len(result.matches), "correct": correct,
            "auto": len(auto), "wrong_auto": wrong_auto, "unmatched_lines": len(result.unmatched_lines)}
