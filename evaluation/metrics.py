"""Shifting cost and choice accuracy for EnergyBridge-Pref."""

import re
from fractions import Fraction
from statistics import mean, stdev

SEEDS = (17, 29, 43)
BANDS = ("low", "middle", "high", "undefined")
LOW = Fraction("0.288")
HIGH = Fraction("4.32")


def outcomes(schedule):
    """Read the two values displayed to a predictor in one schedule."""
    text = schedule["content"]
    cost, = re.findall(r"relative cost is (-?\d+\.\d+)\.", text)
    energy, = re.findall(
        r"projects (-?\d+\.\d+) kWh of electricity use during the requested hour", text
    )
    return Fraction(cost), Fraction(energy)


def shifting_cost(row):
    """Use the same subtraction order for both attributes, with exact arithmetic."""
    ca, ea = outcomes(row["response_a"])
    cb, eb = outcomes(row["response_b"])
    dc, de = ca - cb, ea - eb
    if dc * de >= 0 or abs(dc) < Fraction("0.12") or abs(de) < Fraction("0.20"):
        return None
    return abs(dc / de)


def band(value):
    if value is None:
        return "undefined"
    if value <= LOW:
        return "low"
    if value >= HIGH:
        return "high"
    return "middle"


def accuracy(counts, n):
    """Mean accuracy and sample standard deviation in percentage points."""
    if not counts or n <= 0 or any(not 0 <= c <= n for c in counts):
        raise ValueError("Invalid counts or denominator")
    scores = [Fraction(100 * int(c), n) for c in counts]
    return float(mean(scores)), stdev(scores) if len(scores) > 1 else None


def display(counts, n):
    avg, sd = accuracy(counts, n)
    return f"{avg:.2f}" if sd is None else f"{avg:.2f} ± {sd:.2f}"


def gain(model, reference, n):
    if len(model) != len(reference):
        raise ValueError("Seed count mismatch")
    return 100 * (sum(model) - sum(reference)) / (n * len(model))


def paired_interval(owners, bands, model, reference):
    """Paired bootstrap for the tail gain minus the middle gain, in points."""
    import numpy as np

    # Preserve first occurrence in the input data, independently of prediction order.
    indices = {key: i for i, key in enumerate(dict.fromkeys(owners))}
    if len(indices) != 80 or len(owners) != 240:
        raise ValueError("Expected the full unseen panel")
    ix = np.array([indices[key] for key in owners])
    if not np.all(np.bincount(ix) == 3):
        raise ValueError("Every unseen household must contribute three queries")
    change = np.asarray(model, dtype=int) - np.asarray(reference, dtype=int)
    if change.shape != (240, len(SEEDS)) or len(bands) != 240:
        raise ValueError("Expected paired outcomes across three seeds")
    draws = np.random.default_rng(20261223).multinomial(80, np.full(80, 1 / 80), size=10000)

    def sample(selected):
        mask = np.isin(bands, selected)
        denominator = draws @ (np.bincount(ix[mask], minlength=80) * len(SEEDS))
        numerator = draws @ np.bincount(ix[mask], weights=change[mask].sum(axis=1), minlength=80)
        return np.divide(100 * numerator, denominator, out=np.full(len(draws), np.nan),
                         where=denominator > 0)

    differences = sample(["low", "high"]) - sample(["middle"])
    valid = differences[np.isfinite(differences)]
    if not len(valid):
        raise ValueError("No paired bootstrap draws")
    lo, hi = np.percentile(valid, [2.5, 97.5])
    return lo, hi, len(valid)
