"""Compare exact search modes on identical roots. Run with python -m dev.reply_benchmark."""

import argparse
import gc
import json
import os
import platform
import random
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from dev.reply_cases import Case, cases, oracle
from dev.reply_search import solve

MODES = {
    "plain": (False, False),
    "proof": (True, False),
    "equiv": (False, True),
    "both": (True, True),
}


def run_mode(case: Case, mode: str) -> tuple[int, int, int, dict[str, int]]:
    threats, equiv = MODES[mode]
    return solve(case, threats or equiv, threats=threats, equiv=equiv)


def verify(case: Case) -> dict:
    start = perf_counter_ns()
    score, mask, nodes = oracle(case)
    oracle_ns = perf_counter_ns() - start
    record = {
        "case": asdict(case),
        "oracle": {
            "score": score,
            "best_mask": mask,
            "nodes": nodes,
            "ns": oracle_ns,
        },
        "search": {},
    }
    for mode in MODES:
        value, best, visits, counts = run_mode(case, mode)
        if (value, best) != (score, mask):
            raise AssertionError((case.name, mode, (value, best), (score, mask)))
        record["search"][mode] = {
            "score": value,
            "best_mask": best,
            "nodes": visits,
            "counts": counts,
            "ns": [],
        }
    return record


def measure(corpus: list[Case], records: list[dict], repeats: int) -> None:
    # Cold solver/cache per call, warmed interpreter. Balance order over four rounds.
    modes = list(MODES)
    orders = [(0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1)]
    rng = random.Random(5002)
    indices = list(range(len(corpus)))
    for repeat in range(repeats):
        rng.shuffle(indices)
        for i in indices:
            for j in orders[(repeat + i) % len(orders)]:
                mode = modes[j]
                # Release old objects outside the timing; leave cyclic GC enabled.
                gc.collect(0)
                start = perf_counter_ns()
                value, best, nodes, counts = run_mode(corpus[i], mode)
                elapsed = perf_counter_ns() - start
                entry = records[i]["search"][mode]
                truth = records[i]["oracle"]
                if (value, best, nodes, counts) != (
                    truth["score"],
                    truth["best_mask"],
                    entry["nodes"],
                    entry["counts"],
                ):
                    raise AssertionError((corpus[i].name, mode, "unstable result"))
                entry["ns"].append(elapsed)


def summarize(records: list[dict]) -> dict:
    summary = {
        "roots": len(records),
        "oracle_nodes": sum(r["oracle"]["nodes"] for r in records),
    }
    for mode in MODES:
        samples = [record["search"][mode] for record in records]
        counts: Counter[str] = Counter()
        for sample in samples:
            counts.update(sample["counts"])
        rounds = [sum(times) for times in zip(*(s["ns"] for s in samples), strict=True)]
        summary[mode] = {
            "nodes": sum(s["nodes"] for s in samples),
            "round_ns": rounds,
            "median_ns": median(rounds),
            "faster_than_plain_roots": sum(
                median(sample["ns"]) < median(record["search"]["plain"]["ns"])
                for sample, record in zip(samples, records, strict=True)
            ),
            "counts": dict(counts),
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="write measured JSON Lines here")
    parser.add_argument("--repeats", type=int, default=12)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    corpus = cases()
    records = [verify(case) for case in corpus]
    measure(corpus, records, args.repeats)
    groups = sorted({case.group for case in corpus})
    totals = {"all": summarize(records)}
    totals.update(
        {
            group: summarize([r for r in records if r["case"]["group"] == group])
            for group in groups
        }
    )
    metadata = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "affinity": sorted(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else None,
        "timer": "perf_counter_ns",
        "repeats": args.repeats,
        "case_order_seed": 5002,
    }
    with args.output.open("w", encoding="utf-8") as output:
        for row in ({"environment": metadata}, *records, {"summary": totals}):
            print(json.dumps(row, separators=(",", ":")), file=output)
    print("group      mode    roots      nodes    median ms")
    for group, totals_for_group in totals.items():
        for mode in MODES:
            entry = totals_for_group[mode]
            print(
                f"{group:10s} {mode:5s} {totals_for_group['roots']:6d} "
                f"{entry['nodes']:10,d} {entry['median_ns'] / 1e6:12.3f}"
            )


if __name__ == "__main__":
    main()
