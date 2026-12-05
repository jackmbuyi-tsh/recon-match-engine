import argparse
import time

from recon.generator import evaluate, generate
from recon.matcher import match


def main() -> None:
    p = argparse.ArgumentParser(prog="recon")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="generate a day of data with known answers and match it")
    d.add_argument("--items", type=int, default=2000)
    d.add_argument("--seed", type=int, default=1)
    d.add_argument("--many-to-one", type=float, default=0.2, help="share of lines that settle several items")
    a = p.parse_args()
    gen = generate(a.items, a.seed, a.many_to_one)
    t = time.perf_counter()
    res = match(gen.lines, gen.items)
    took = time.perf_counter() - t
    r = evaluate(gen, res)
    print(f"{r['lines']} lines, {a.items} open items, seed {a.seed}: {took:.2f}s")
    print(f"matched {r['matched']} (correct {r['correct']}), auto-posted {r['auto']} (wrong {r['wrong_auto']}), "
          f"unmatched lines {r['unmatched_lines']}")


if __name__ == "__main__":
    main()
