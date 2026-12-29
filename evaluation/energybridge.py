"""Read the English EnergyBridge-Pref benchmark locally with PyArrow."""

import argparse
import json
import shutil
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
# Git checkout, single-folder release, or separate data and software archives.
ROOTS = (HERE, HERE.parent, HERE.parent / "EnergyBridge-Pref")
DATA = next(
    (root / "data" for root in ROOTS if (root / "data" / "EnergyBridge-Pref").is_dir()),
    None,
)
if DATA is None:
    raise FileNotFoundError(
        "Cannot locate data/EnergyBridge-Pref. Keep evaluation/ beside data/ "
        "or extract the data and scorer archives into the same directory."
    )
SIZES = {"seen": 120, "unseen": 80, "pool": 1000}


def _read(folder, stem):
    return pq.read_table(folder / f"{stem}.parquet", use_threads=False).to_pylist()


def _require(valid, message):
    if not valid:
        raise ValueError(message)


def _households(split, root):
    """Group comparisons by household and verify all three history links."""
    if split not in SIZES:
        raise ValueError("Expected seen, unseen or pool")
    dataset = "EnergyBridge-1000" if split == "pool" else "EnergyBridge-Pref"
    base = Path(root) / dataset
    folder = base / split
    choices = _read(base, "history_choices")
    labels = {r["conversation_id"]: r["chosen"] for r in choices}
    expected = 7000 if split == "pool" else 1400
    _require(len(labels) == len(choices) == expected, "Incomplete or duplicate labels")
    _require(all(type(x) is int and x in (0, 1) for x in labels.values()), "Bad label")

    past = _read(folder, "history_text")
    tests = _read(folder, "test")
    links = _read(folder, "history_map")
    n = SIZES[split]
    _require(len(past) == 7 * n and len(tests) == len(links) == 3 * n, "Wrong split size")

    users, ids = set(), set()
    for i in range(n):
        history = past[7 * i : 7 * i + 7]
        queries = tests[3 * i : 3 * i + 3]
        uid = history[0]["user_id"]
        _require(uid not in users, "Duplicate household")
        users.add(uid)
        keys = [r["conversation_id"] for r in history]
        for day, row in enumerate(history + queries):
            key = row["conversation_id"]
            _require(row["user_id"] == uid and key not in ids, "Invalid comparison ID")
            ids.add(key)
            _require((key in labels) == (day < 7), "Missing feedback or exposed answer")
            _require(set(row) == {"user_id", "conversation_id", "context",
                                  "response_a", "response_b"}, "Unexpected text field")
            _require(row["response_a"] != row["response_b"], "Identical schedules")
            if day >= 7:
                link = links[3 * i + day - 7]
                _require(link == {"conversation_id": key, "history_ids": keys},
                         "Unexpected household or history order")
        observed = [dict(r, chosen=labels[r["conversation_id"]]) for r in history]
        yield uid, observed, queries


def examples(split="unseen", root=DATA):
    """Yield a household's observed history and one unlabeled target at a time.

    Use 'seen' and 'unseen' for evaluation. Each query has seven history days.
    'fit' provides four history days and a top-level label for a day 5–7 query.
    'pool' includes the benchmark households and is for exploration only.
    """
    for uid, history, queries in _households("seen" if split == "fit" else split, root):
        if split == "fit":
            history, queries = history[:4], history[4:]
        for row in queries:
            target = {k: v for k, v in row.items() if k != "chosen"}
            item = {"user_id": uid, "history": history, "target": target}
            if split == "fit":
                item["chosen"] = row["chosen"]
            yield item


def verify(root=DATA):
    """Validate input data without model calls or access to test labels."""
    pool = {uid: (h, q) for uid, h, q in _households("pool", root)}
    pool_ids = {r["conversation_id"] for h, q in pool.values() for r in h + q}
    _require(len(pool_ids) == 10000, "Duplicate pool comparison")
    pre_users, pre_ids = set(), set()
    for split in ("seen", "unseen"):
        for uid, history, queries in _households(split, root):
            _require(uid not in pre_users, "Overlapping EnergyBridge-Pref splits")
            _require(pool.get(uid) == (history, queries), "EnergyBridge-Pref differs from the pool")
            pre_users.add(uid)
            pre_ids.update(r["conversation_id"] for r in history + queries)
    for name, n in (("quality_flags", 1), ("tariff_controls", 9)):
        flags = _read(Path(root), name)
        ids = {r["conversation_id"] for r in flags}
        _require(len(flags) == len(ids) == n and ids <= pool_ids - pre_ids,
                 "Invalid diagnostic record")
    return len(pool_ids), len(pre_ids)


def export_prt(dest, root=DATA):
    """Export only the seven history choices and the two sets of model inputs."""
    base = Path(root) / "EnergyBridge-Pref"
    dest = Path(dest)
    labels = {row["conversation_id"]: row["chosen"] for split in ("seen", "unseen")
              for _, history, _ in _households(split, root) for row in history}
    _require(len(labels) == 1400, "Expected exactly 1,400 observed labels")
    dest.mkdir(parents=True, exist_ok=False)
    for split in ("seen", "unseen"):
        (dest / split).mkdir()
        for file in ("history_text.parquet", "test.parquet", "history_map.parquet"):
            shutil.copyfile(base / split / file, dest / split / file)
    (dest / "history_choices.json").write_text(json.dumps(labels, sort_keys=True))
    print(f"Wrote PRT input to {dest} with {len(labels):,} history choices.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-prt", type=Path, help="New directory for the PRT converter")
    args = parser.parse_args()
    total, panel = verify()
    print(f"Verified {total:,} comparisons, including {panel:,} in EnergyBridge-Pref.")
    for name in ("fit", "seen", "unseen"):
        count = sum(1 for item in examples(name))
        print(f"{name:>6}  {count} targets")
    if args.export_prt:
        export_prt(args.export_prt)
