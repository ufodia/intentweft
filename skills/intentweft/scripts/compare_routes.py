#!/usr/bin/env python3
"""Compare paired route timings without sending requests or pooling unlike paths."""

import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path


COLUMNS = ["case_id", "route", "client_region", "start", "cache", "baseline_ms", "candidate_ms"]
OUTCOMES = {"error", "timeout", "mismatch", "missing"}


def parse_result(value: str, line: int) -> str | float:
    if value in OUTCOMES:
        return value
    try:
        duration = float(value)
    except ValueError:
        raise ValueError(f"Line {line}: expected milliseconds or a named outcome") from None
    if not math.isfinite(duration) or duration < 0:
        raise ValueError(f"Line {line}: expected finite, nonnegative milliseconds")
    return duration


def summarize(pairs: list) -> dict:
    baseline = []
    candidate = []
    outcomes = {"baseline": Counter(), "candidate": Counter()}
    for before, after in pairs:
        if isinstance(before, str):
            outcomes["baseline"][before] += 1
        if isinstance(after, str):
            outcomes["candidate"][after] += 1
        if isinstance(before, float) and isinstance(after, float):
            baseline.append(before)
            candidate.append(after)

    baseline.sort()
    candidate.sort()
    count = len(baseline)
    result = {"cases": len(pairs), "matched_successes": count, "outcomes": outcomes}
    for percentile in (50, 95):
        key = f"p{percentile}_ms"
        if not count:
            result[key] = None
            continue
        index = (percentile * count + 99) // 100 - 1
        result[key] = {
            "baseline": baseline[index],
            "candidate": candidate[index],
            "delta": candidate[index] - baseline[index],
        }
    return result


def compare(source) -> list:
    reader = csv.reader(source, strict=True)
    if next(reader, None) != COLUMNS:
        raise ValueError("Expected header " + ",".join(COLUMNS))
    groups = defaultdict(list)
    seen_ids = set()
    for fields in reader:
        line = reader.line_num
        if len(fields) != len(COLUMNS) or any(not field.strip() for field in fields):
            raise ValueError(f"Line {line}: expected {len(COLUMNS)} populated fields")
        case, route, region, start, cache, before, after = (field.strip() for field in fields)
        if case in seen_ids:
            raise ValueError(f"Line {line}: duplicate case_id")
        seen_ids.add(case)
        if start not in {"cold", "warm", "none", "unknown"}:
            raise ValueError(f"Line {line}: invalid start state")
        if cache not in {"hit", "miss", "bypass", "unknown"}:
            raise ValueError(f"Line {line}: invalid cache state")
        groups[route, region, start, cache].append((parse_result(before, line), parse_result(after, line)))
    if not groups:
        raise ValueError("No observations supplied")
    return [
        {"route": route, "client_region": region, "start": start, "cache": cache, **summarize(pairs)}
        for (route, region, start, cache), pairs in sorted(groups.items())
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args()
    try:
        with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
            groups = compare(source)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(groups, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
