"""Educational Basel formula helpers requiring complete, independently classified inputs."""
from __future__ import annotations


def lcr_proxy(level1: float, level2a: float, level2b: float, outflows: float, inflows: float) -> float:
    """Simplified capped HQLA / net outflows; omits secured-financing unwind.

    Inputs must already meet eligibility and encumbrance tests. Never feed aggregate
    CODAL securities or the illustrative marketable sleeve into this function.
    """
    if min(level1, level2a, level2b, outflows, inflows) < 0 or outflows <= 0:
        raise ValueError("Invalid classified LCR inputs")
    a = .85 * level2a
    b = .5 * level2b  # Only for an eligible 50%-haircut subclass; other 2B types vary.
    b = min(b, 15 / 85 * (level1 + a), .25 * level1)
    level2 = min(a + b, 2 / 3 * level1)
    net = outflows - min(inflows, .75 * outflows)
    return (level1 + level2) / net


def nsfr_proxy(asf: dict[str, tuple[float, float]], rsf: dict[str, tuple[float, float]]) -> float:
    """Weighted ASF/RSF with caller-supplied documented categories and factors.

    Fails on empty/missing categories; does not classify CODAL aggregates.
    """
    if not asf or not rsf:
        raise ValueError("Complete categorized ASF and RSF are required")
    for category in (asf, rsf):
        if any(amount < 0 or not 0 <= factor <= 1 for amount, factor in category.values()):
            raise ValueError("Invalid amount or factor")
    denominator = sum(amount * factor for amount, factor in rsf.values())
    if denominator <= 0:
        raise ValueError("RSF must be positive")
    return sum(amount * factor for amount, factor in asf.values()) / denominator
