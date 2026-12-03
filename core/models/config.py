from dataclasses import dataclass

SUB_DIMENSION_NUM:int = 5#游戏的可选评价维度数量固定

@dataclass(frozen=True)
class TierBound:
    """一个挡位的分数区间 [min, max)。"""
    name: str
    min_score: float
    max_score: float

# 按分数从高到低排列的挡位表
TIER_BOUNDS: list[TierBound] = [
    TierBound("A", 90.0, 100.0),
    TierBound("B", 80.0, 90.0),
    TierBound("C", 60.0, 80.0),
    TierBound("D", 60.0, 60.0),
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

def score_to_grade(score: float) -> int|None:
    for i, bound in enumerate(TIER_BOUNDS):
        if bound.min_score <= score <= bound.max_score:
            return i
    return TIER_NUM - 1