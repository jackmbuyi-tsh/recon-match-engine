# recon-match-engine

An engine that matches bank statement lines to open invoices and bills, the way finance teams reconcile cash in an ERP. Real statements are messy: one deposit can pay several invoices, two partial payments can settle one bill, and bank fees or FX differences leave small gaps. The engine covers:
- **one-to-one matching** by currency, amount, date window and references in the bank text
- **many-to-one and one-to-many matching**: one deposit for several invoices, several payments for one bill
- **tolerances** for bank fees, rounding and FX differences, with the difference booked to the right account
- **safe auto-posting**: only certain matches are posted; anything ambiguous goes to a review queue
- **undo**: a posted match can be reversed and the items reopened

## The hard problem

Many-to-one matching is a subset-sum problem, which is NP-complete. The engine has to find exact combinations quickly on real volumes, never auto-post an ambiguous match, and give the same result on every run. Tolerances make the search space much larger, because many more combinations come close.

## Targets

- 20,000 statement lines against 100,000 open items matched in under 60 seconds on 4 cores
- proposed matches identical to a brute-force oracle on small cases (up to 12 open items)
- zero wrong auto-posts on generated data with known answers, and at least 90% of lines matched
- deterministic: the same input in any order always gives the same matches

## Plan

1. One-to-one matching with blocking by currency and amount, scoring and safe auto-posting.
2. Many-to-one with a bounded subset search, checked against a brute-force oracle.
3. Tolerances for fees, rounding and FX.
4. Auto-post rules, review queue, undo, PostgreSQL storage.
5. Scale to 100,000 open items, parallelism, property-based tests.

## Stack

Python 3.12, PostgreSQL 16 for open items and matches, SQLAlchemy 2, FastAPI, pydantic, pytest and hypothesis. Test data is generated with seeds and has known answers. It uses codes only (`BL-00042`, `INV-00042`, `CP-017`), never names or account numbers. No internet, GPU or Docker needed.

## Status

This is the starting scaffold.

| Area | State |
|---|---|
| Model: statement lines, open items, signs by kind, exact money (no floats) | done |
| One-to-one matching: blocking by currency and amount, date window, reference score | done |
| Safe auto-posting: ties and low scores go to review | done |
| Seeded generator with known answers, evaluation (correct, wrong auto-posts) | done |
| CLI: `python -m recon demo` | done |
| Many-to-one and one-to-many matching, brute-force oracle | planned |
| Tolerances for fees, rounding and FX | planned |
| Review queue, undo, PostgreSQL storage, API | planned |
| 100,000 open items in under 60 s, parallelism, property-based tests | planned |

`tests/test_recon.py` has one test marked `xfail(strict=True)`: a deposit that
pays three invoices exactly is left unmatched.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python -m recon demo
```

## License

MIT, see [LICENSE](LICENSE).
