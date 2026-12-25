"""Reproducible statistical calculations using Python 3.10+ stdlib only."""

from __future__ import annotations

import math
import random
import statistics
from typing import Any

Z_95 = 1.959963984540054


def wilson_ci_95(successes: int, total: int) -> tuple[float, float] | None:
    """Compute exact 95% Wilson score confidence interval for a binomial proportion."""
    if total <= 0:
        return None
    if successes < 0 or successes > total:
        raise ValueError(f"Invalid binomial counts: successes={successes}, total={total}")
    p = successes / total
    z2 = Z_95 * Z_95
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (Z_95 * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    lo = max(0.0, center - half)
    hi = min(1.0, center + half)
    return (round(lo, 4), round(hi, 4))


def describe_values(values: list[float]) -> dict[str, Any]:
    """Compute descriptive statistics for a non-empty or empty list of numbers."""
    n = len(values)
    if n == 0:
        return {"n": 0, "mean": None, "median": None, "std_dev": None, "min": None, "max": None, "iqr": None}
    sorted_v = sorted(values)
    mean_v = sum(sorted_v) / n
    med_v = statistics.median(sorted_v)
    sd_v = statistics.stdev(sorted_v) if n >= 2 else None
    if n >= 4:
        q1, _, q3 = statistics.quantiles(sorted_v, n=4, method="inclusive")
        iqr_v: float | None = q3 - q1
    else:
        iqr_v = None
    return {
        "n": n,
        "mean": round(mean_v, 4),
        "median": round(float(med_v), 4),
        "std_dev": round(float(sd_v), 4) if sd_v is not None else None,
        "min": round(float(sorted_v[0]), 4),
        "max": round(float(sorted_v[-1]), 4),
        "iqr": round(float(iqr_v), 4) if iqr_v is not None else None,
    }


def exact_sign_test_p(diffs: list[float]) -> float | None:
    """Exact two-sided paired sign test p-value (ignores exact zero ties)."""
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    n = pos + neg
    if n == 0:
        return None
    k = min(pos, neg)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 6)


def paired_bootstrap_ci_95(
    diffs: list[float],
    *,
    n_resamples: int = 2000,
    seed: int = 20261225,
) -> tuple[float, float] | None:
    """Deterministic seeded paired bootstrap percentile 95% CI for mean delta."""
    n = len(diffs)
    if n < 2:
        return None
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        sample_sum = sum(diffs[rng.randrange(n)] for _ in range(n))
        means.append(sample_sum / n)
    means.sort()
    lo_idx = int(0.025 * (n_resamples - 1))
    hi_idx = int(0.975 * (n_resamples - 1))
    return (round(means[lo_idx], 4), round(means[hi_idx], 4))


def cohens_dz(diffs: list[float]) -> float | None:
    """Paired standardized effect size d_z = mean(diff) / sd(diff)."""
    if len(diffs) < 2:
        return None
    sd = statistics.stdev(diffs)
    if sd == 0.0:
        return None
    return round((sum(diffs) / len(diffs)) / sd, 4)


def classify_paired_result(
    *,
    n_pairs: int,
    ci_95: tuple[float, float] | None,
    trials_per_case: int,
    is_complete: bool,
    comparability_warnings: list[str],
) -> str:
    """Conservative statistical label preventing hype on small/incomplete/uncontrolled samples."""
    if n_pairs == 0:
        return "empty"
    if not is_complete or comparability_warnings or n_pairs < 10 or ci_95 is None:
        return "insufficient"
    lo, hi = ci_95
    if lo <= 0.0 <= hi:
        return "inconclusive"
    if n_pairs < 30 or trials_per_case < 3:
        return "directional_not_confirmatory"
    return "statistically_distinct"


def quadratic_weighted_kappa(
    ratings_a: list[int],
    ratings_b: list[int],
    *,
    min_score: int = 1,
    max_score: int = 5,
) -> float | None:
    """Exact quadratic weighted Cohen's kappa for ordinal scales (returns None if degenerate)."""
    if len(ratings_a) != len(ratings_b):
        raise ValueError("Rating vectors must have equal length")
    n = len(ratings_a)
    if n == 0:
        return None
    k = max_score - min_score + 1
    obs = [[0] * k for _ in range(k)]
    hist_a = [0] * k
    hist_b = [0] * k
    for a, b in zip(ratings_a, ratings_b):
        ia = a - min_score
        ib = b - min_score
        if not (0 <= ia < k and 0 <= ib < k):
            raise ValueError(f"Rating out of bounds [{min_score}, {max_score}]: ({a}, {b})")
        obs[ia][ib] += 1
        hist_a[ia] += 1
        hist_b[ib] += 1

    denom_sq = float((k - 1) ** 2)
    observed_disagreement = 0.0
    expected_disagreement = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / denom_sq
            observed_disagreement += w * (obs[i][j] / n)
            expected_disagreement += w * ((hist_a[i] / n) * (hist_b[j] / n))
    if expected_disagreement == 0.0:
        return None
    return round(1.0 - (observed_disagreement / expected_disagreement), 4)


def binary_cohens_kappa(flags_a: list[bool], flags_b: list[bool]) -> float | None:
    """Unweighted Cohen's kappa for binary critical-failure flags (None if degenerate)."""
    if len(flags_a) != len(flags_b):
        raise ValueError("Flag vectors must have equal length")
    n = len(flags_a)
    if n == 0:
        return None
    agree = sum(1 for a, b in zip(flags_a, flags_b) if a == b)
    po = agree / n
    pa_true = sum(1 for a in flags_a if a) / n
    pb_true = sum(1 for b in flags_b if b) / n
    pe = pa_true * pb_true + (1.0 - pa_true) * (1.0 - pb_true)
    if pe >= 1.0:
        return None
    return round((po - pe) / (1.0 - pe), 4)
