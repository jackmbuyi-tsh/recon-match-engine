from datetime import date
from decimal import Decimal

import pytest

from recon.generator import evaluate, generate
from recon.matcher import match
from recon.model import ItemKind, MatchStatus, OpenItem, StatementLine
from recon.money import money

D = date(2026, 3, 10)


def inv(i, amount, d=D):
    return OpenItem(i, ItemKind.INVOICE, d, amount, "USD", "CP-001")


def line(i, amount, ref="", d=D, cur="USD"):
    return StatementLine(i, d, amount, cur, ref)


def test_money_rejects_floats_and_extra_decimals():
    with pytest.raises(TypeError):
        money(10.5, "USD")
    with pytest.raises(ValueError):
        money("10.555", "USD")
    assert money("100", "JPY") == Decimal("100")
    assert money("1.250", "KWD") == Decimal("1.250")


def test_item_sign_follows_kind():
    with pytest.raises(ValueError):
        OpenItem("BILL-1", ItemKind.BILL, D, "50.00", "USD")


def test_exact_amount_with_reference_is_auto_posted():
    r = match([line("BL-1", "120.00", "PMT INV-7")], [inv("INV-7", "120.00"), inv("INV-8", "99.00")])
    assert [(m.line_id, m.item_ids, m.status) for m in r.matches] == [("BL-1", ("INV-7",), MatchStatus.AUTO)]
    assert r.unmatched_items == ["INV-8"]


def test_two_identical_candidates_go_to_review_not_auto():
    r = match([line("BL-1", "50.00", "DEPOSIT")], [inv("INV-1", "50.00"), inv("INV-2", "50.00")])
    assert r.matches[0].status is MatchStatus.REVIEW
    assert r.auto() == []


def test_reference_breaks_the_tie():
    r = match([line("BL-1", "50.00", "PMT INV-2")], [inv("INV-1", "50.00"), inv("INV-2", "50.00")])
    assert r.matches[0].item_ids == ("INV-2",) and r.matches[0].status is MatchStatus.AUTO


def test_outside_date_window_or_other_currency_is_not_a_candidate():
    r = match([line("BL-1", "50.00", d=date(2026, 5, 1)), line("BL-2", "50.00", cur="CAD")], [inv("INV-1", "50.00")])
    assert r.matches == [] and sorted(r.unmatched_lines) == ["BL-1", "BL-2"]


def test_an_item_is_used_once():
    r = match([line("BL-1", "50.00", "PMT INV-1"), line("BL-2", "50.00", "PMT INV-1")], [inv("INV-1", "50.00")])
    assert len(r.matches) == 1 and r.unmatched_lines == ["BL-2"]


@pytest.mark.parametrize("seed", range(5))
def test_one_to_one_data_never_gives_a_wrong_auto_post(seed):
    gen = generate(500, seed)
    r = evaluate(gen, match(gen.lines, gen.items))
    assert r["wrong_auto"] == 0
    assert r["correct"] >= 0.95 * r["lines"]


def test_same_input_same_result():
    gen = generate(300, 3, 0.2)
    assert match(gen.lines, gen.items) == match(list(reversed(gen.lines)), list(reversed(gen.items)))


@pytest.mark.xfail(strict=True, reason="Planned work (S2): many-to-one. One deposit that pays three invoices "
                   "exactly is left unmatched, because S0 only matches one line to one item.")
def test_one_deposit_paying_three_invoices():
    items = [inv("INV-1", "100.00"), inv("INV-2", "250.00"), inv("INV-3", "75.50"), inv("INV-4", "40.00")]
    r = match([line("BL-1", "425.50", "DEPOSIT")], items)
    assert [sorted(m.item_ids) for m in r.matches] == [["INV-1", "INV-2", "INV-3"]]
