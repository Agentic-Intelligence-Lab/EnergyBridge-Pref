"""Inspect one test case or generate a file of constant predictions."""

import argparse
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from energybridge import examples


def comparison(row):
    """Only the text of the question and its alternatives goes to the predictor."""
    return {
        "context": row["context"][0]["content"],
        "A": row["response_a"]["content"],
        "B": row["response_b"]["content"],
    }


def model_input(item):
    history = [
        {**comparison(row), "choice": "AB"[row["chosen"]]}
        for row in item["history"]
    ]
    return history, comparison(item["target"])


def predict(history, target):
    """Replace this example with your model. Return 0 for A or 1 for B."""
    return 0


def predictions():
    for split in ("seen", "unseen"):
        for item in examples(split):
            history, target = model_input(item)
            yield {
                "conversation_id": item["target"]["conversation_id"],
                "prediction": predict(history, target),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, help="New predictions.parquet file")
    args = parser.parse_args()
    if args.output is None:
        history, target = model_input(next(examples("unseen")))
        print("Days 1–7:", " ".join(day["choice"] for day in history))
        print(target["context"], "A. " + target["A"], "B. " + target["B"], sep="\n\n")
        return

    if args.output.suffix != ".parquet" or args.output.exists():
        parser.error("Choose a new .parquet file.")
    table = pa.Table.from_pylist(list(predictions()))
    with args.output.open("xb") as stream:
        pq.write_table(table, stream)
    print(f"Wrote {len(table)} predictions to {args.output}")


if __name__ == "__main__":
    main()
