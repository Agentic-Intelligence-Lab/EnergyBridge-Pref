"""Score EnergyBridge predictions in the displayed schedule order."""

import argparse
import json
from pathlib import Path

import pyarrow.parquet as pq

from energybridge import DATA, _households
from metrics import SEEDS, band, display, gain, paired_interval, shifting_cost

ANSWERS = DATA.parent / "answers"


def predictions_from(path, membership):
    """Read one Parquet run, three seed columns or native PRT prediction records."""
    if path.suffix == ".jsonl":
        width = len(SEEDS)
        with path.open(encoding="utf-8") as f:
            data = [json.loads(line) for line in f if line.strip()]
        rows = ((row["key"], row["chosen"], row["split"]) for row in data)
    else:
        table = pq.ParquetFile(path)
        fields = table.schema_arrow.names
        columns = ["prediction"] if "prediction" in fields else [f"seed_{s}" for s in SEEDS]
        if sorted(fields) != sorted(["conversation_id", *columns]):
            raise ValueError("Expected conversation_id and prediction or three seed columns")
        width = len(columns)
        rows = ((row["conversation_id"], [row[k] for k in columns], None)
                for row in table.read(use_threads=False).to_pylist())
    result = {}
    for key, choices, split in rows:
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("Missing or duplicate comparison ID")
        if key not in membership:
            raise ValueError("Prediction ID outside the requested split")
        if path.suffix == ".jsonl" and membership[key] != split:
            raise ValueError("Split does not match the query ID")
        if not isinstance(choices, list) or len(choices) != width:
            raise ValueError("Expected one choice per seed")
        result[key] = tuple(x if type(x) is int and x in (0, 1) else None for x in choices)
    return width, result


def references(name, splits, root=ANSWERS):
    """Check all ten days against the input index and group the last three by split."""
    fields = ["user_id", "conversation_id", "day", "chosen"]
    table = pq.ParquetFile(Path(root) / f"{name}.parquet")
    rows = table.read(columns=fields, use_threads=False).to_pylist()
    records = {r["conversation_id"]: r for r in rows}
    if len(records) != len(rows):
        raise ValueError("Duplicate answer ID")

    groups = {s: {} for s in splits}
    for split in splits:
        for uid, history, queries in _households(split, DATA):
            for d, row in enumerate(history + queries, 1):
                key = row["conversation_id"]
                answer = records.pop(key, None)
                if not answer or (answer["user_id"], answer["day"]) != (uid, d):
                    raise ValueError("Answer does not match the household and day")
                value = answer["chosen"]
                if type(value) is not int or value not in (0, 1):
                    raise ValueError("Invalid reference choice")
                if d <= 7:
                    if row["chosen"] != value:
                        raise ValueError("History differs from the answer table")
                else:
                    groups[split][key] = value
    if records:
        raise ValueError("Answers contain unknown comparisons")
    return groups


def evaluate(groups, width, predictions):
    """Return correct counts by seed. Keep invalid and missing entries in the denominator."""
    correct = {}
    for split, labels in groups.items():
        invalid = 0
        for key, label in labels.items():
            row = predictions.get(key, (None,) * width)
            correct[key] = tuple(int(x == label) for x in row)
            invalid += row.count(None)
        print_counts(split, labels, correct, invalid)
    if len(groups) > 1:
        invalid = sum(predictions.get(k, (None,) * width).count(None) for k in correct)
        print_counts("overall", correct, correct, invalid)
    return correct


def totals(keys, correct):
    return tuple(map(sum, zip(*(correct[k] for k in keys))))


def print_counts(split, labels, correct, invalid):
    counts = totals(labels, correct)
    raw = ", ".join(f"{c}/{len(labels)}" for c in counts)
    print(f"{split:<7} {raw}  {display(counts, len(labels))}%  missing or invalid {invalid}")


def by_cost(correct, reference=None):
    owners, bands, keys = [], [], []
    for uid, _, queries in _households("unseen", DATA):
        for row in queries:
            owners.append(uid)
            keys.append(row["conversation_id"])
            bands.append(band(shifting_cost(row)))

    print("\nUnseen accuracy (%) by shifting cost")
    gains = {}
    for name, accepted in (("tails", {"low", "high"}), ("low", {"low"}),
                           ("high", {"high"}), ("middle", {"middle"}), ("all", set(bands))):
        subset = [k for k, b in zip(keys, bands) if b in accepted]
        n = len(subset)
        counts = totals(subset, correct)
        line = f"{name:<7} n={n:<4} model {display(counts, n)}"
        if reference is not None:
            base = totals(subset, reference)
            gains[name] = gain(counts, base, n)
            line += f"  reference {display(base, n)}  gain {gains[name]:+.2f} pp"
        print(line)
    if reference is not None:
        print(f"Tail gain minus middle gain: {gains['tails'] - gains['middle']:+.2f} pp")
        if len(correct[keys[0]]) == len(SEEDS):
            lo, hi, valid = paired_interval(owners, bands, [correct[k] for k in keys],
                                            [reference[k] for k in keys])
            print(f"Paired 95% interval [{lo:.2f}, {hi:.2f}] pp ({valid:,} valid draws)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path, help="Parquet predictions or PRT predictions.jsonl")
    parser.add_argument("--split", choices=("seen", "unseen", "pref", "pre", "pool"), default="pref")
    parser.add_argument("--reference", type=Path, help="Matched predictions for the personal reference")
    args = parser.parse_args()
    if args.split == "pool":
        groups = references("EnergyBridge-1000", ("pool",))
    else:
        groups = references("EnergyBridge-Pref", ("seen", "unseen"))
        if args.split in ("seen", "unseen"):
            groups = {args.split: groups[args.split]}
    membership = {k: s for s, labels in groups.items() for k in labels}
    width, predictions = predictions_from(args.predictions, membership)
    print("Accuracy by seed (17, 29, 43), mean ± sample SD" if width == 3 else "Accuracy")
    correct = evaluate(groups, width, predictions)
    reference = None
    if args.reference:
        ref_width, ref = predictions_from(args.reference, membership)
        if ref_width != width:
            parser.error("The two files must use the same number of seeds")
        print("\nPersonal reference")
        reference = evaluate(groups, width, ref)
    if "unseen" in groups:
        by_cost(correct, reference)


if __name__ == "__main__":
    main()
