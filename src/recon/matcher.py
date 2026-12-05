"""One-to-one matching with blocking by currency and exact amount.

A line is auto-posted only when exactly one candidate has the best score and that
score is high enough. Anything ambiguous goes to review. Many-to-one matching,
tolerances and FX are planned (see README).
"""
import re
from collections import defaultdict
from dataclasses import dataclass

from recon.model import Match, MatchResult, MatchStatus, OpenItem, StatementLine

_TOKEN = re.compile(r"[A-Z]+-\d+")


@dataclass(frozen=True)
class MatchSettings:
    date_window_days: int = 10
    auto_threshold: float = 0.9


def score(line: StatementLine, item: OpenItem, settings: MatchSettings) -> float:
    """0..1. Exact amount is required to be a candidate at all; the score ranks candidates."""
    days = abs((line.value_date - item.due_date).days)
    if days > settings.date_window_days:
        return 0.0
    s = 0.6 + 0.2 * (1 - days / max(settings.date_window_days, 1))
    tokens = set(_TOKEN.findall(line.reference.upper()))
    if item.id.upper() in tokens:
        s += 0.2
    return round(min(s, 1.0), 6)


def match(lines: list[StatementLine], items: list[OpenItem], settings: MatchSettings | None = None) -> MatchResult:
    settings = settings or MatchSettings()
    block: dict[tuple, list[OpenItem]] = defaultdict(list)
    for it in items:
        block[(it.currency, it.amount)].append(it)

    used: set[str] = set()
    result = MatchResult()
    # Deterministic order: by date, then id.
    for line in sorted(lines, key=lambda l: (l.value_date, l.id)):
        cands = [(score(line, it, settings), it) for it in block[(line.currency, line.amount)] if it.id not in used]
        cands = [(s, it) for s, it in cands if s > 0]
        if not cands:
            result.unmatched_lines.append(line.id)
            continue
        cands.sort(key=lambda c: (-c[0], c[1].id))
        best_score, best = cands[0]
        tied = len(cands) > 1 and cands[1][0] == best_score
        if tied:
            status, reason = MatchStatus.REVIEW, f"{sum(1 for s, _ in cands if s == best_score)} items share the best score"
        elif best_score >= settings.auto_threshold:
            status, reason = MatchStatus.AUTO, "single best candidate above the auto threshold"
        else:
            status, reason = MatchStatus.REVIEW, "best candidate below the auto threshold"
        used.add(best.id)
        result.matches.append(Match(line.id, (best.id,), best_score, status, reason))
    result.unmatched_items = sorted(it.id for it in items if it.id not in used)
    return result
