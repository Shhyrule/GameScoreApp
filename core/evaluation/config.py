from dataclasses import dataclass


@dataclass(frozen=True)
class TierBound:
    """一个挡位的分数区间 [min, max)。"""
    name: str
    min_score: float
    max_score: float


# 按分数从高到低排列的挡位表
TIER_BOUNDS: list[TierBound] = [
    TierBound("A", 90.0, 100.0),
    TierBound("B", 75.0, 90.0),
    TierBound("C", 60.0, 75.0),
    TierBound("D", 0.0, 60.0),
]

TIER_NUM = len(TIER_BOUNDS)

def get_max_score(tier: int) -> float | None:
    if 0 <= tier < TIER_NUM:
        return TIER_BOUNDS[tier].max_score
    return None

def get_min_score(tier: int) -> float | None:
    if 0 <= tier < TIER_NUM:
        return TIER_BOUNDS[tier].min_score
    return None

