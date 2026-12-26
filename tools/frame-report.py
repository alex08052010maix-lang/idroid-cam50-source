#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Summarize opt-in gpu-host --trace-frames records; this is not presented-FPS telemetry."""
import argparse
import math
import re
from collections import Counter

LINE = re.compile(r"\\bframe:.*?\\bop=(\\S+).*?\\bstate=(\\S+).*?\\bns=([0-9,]+)")
STAGES = ("Start", "Ready", "Locked", "Posted", "Notified", "Returned", "End")


def read_records(path):
    records = []
    with open(path, "r", encoding="utf-8", errors="replace") as source:
        for line in source:
            match = LINE.search(line)
            if not match:
                continue
            stamps = [int(value) for value in match.group(3).split(",")]
            if len(stamps) != len(STAGES):
                continue
            records.append({"op": match.group(1), "state": match.group(2), "stamps": stamps})
    return records


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def summarize(records):
    print("GPU frame trace: request-pipeline timings (not SurfaceFlinger presented FPS)")
    print(f"Records: {len(records)}")
    ops = Counter(record["op"] for record in records)
    states = Counter(record["state"] for record in records)
    print("Operations: " + (", ".join(f"{key}={ops[key]}" for key in sorted(ops)) or "none"))
    print("States: " + (", ".join(f"{key}={states[key]}" for key in sorted(states)) or "none"))

    intervals = {f"{STAGES[i]}->{STAGES[i + 1]}": [] for i in range(len(STAGES) - 1)}
    intervals["Start->End"] = []
    for record in records:
        stamps = record["stamps"]
        for i, label in enumerate(STAGES[:-1]):
            left, right = stamps[i], stamps[i + 1]
            if left and right >= left:
                intervals[f"{label}->{STAGES[i + 1]}"].append((right - left) / 1_000_000)
        if stamps[0] and stamps[-1] >= stamps[0]:
            intervals["Start->End"].append((stamps[-1] - stamps[0]) / 1_000_000)

    print("Stage intervals in ms (p50 / p90 / p99 / max):")
    found = False
    for label, values in intervals.items():
        if not values:
            continue
        found = True
        print(f"  {label}: {percentile(values, .50):.3f} / {percentile(values, .90):.3f} / "
              f"{percentile(values, .99):.3f} / {max(values):.3f}  (n={len(values)})")
    if not found:
        print("  no complete timestamp pairs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", help="gpu-host.log from the iDroid shared log archive")
    args = parser.parse_args()
    records = read_records(args.log)
    if not records:
        parser.error("no frame-trace records found; enable GPU frame tracing and reboot iDroid first")
    summarize(records)


if __name__ == "__main__":
    main()
