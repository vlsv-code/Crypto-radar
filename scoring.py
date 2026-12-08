"""Crypto Radar scoring helper.

This module scores already-collected metrics. It does not fetch market data
and does not place trades.
"""
from dataclasses import dataclass

@dataclass
class Metrics:
    volume_points: float = 0       # 0..25
    price_points: float = 0        # 0..20
    oi_points: float = 0           # 0..20
    liquidity_points: float = 0    # 0..15
    funding_points: float = 0      # 0..10
    structure_points: float = 0    # 0..10

def score(m: Metrics) -> int:
    values = [
        (m.volume_points, 25),
        (m.price_points, 20),
        (m.oi_points, 20),
        (m.liquidity_points, 15),
        (m.funding_points, 10),
        (m.structure_points, 10),
    ]
    total = 0.0
    for value, cap in values:
        if not 0 <= value <= cap:
            raise ValueError(f"Score component must be between 0 and {cap}")
        total += value
    return round(total)

def label(total: int) -> str:
    if total >= 70:
        return "STRONG_CANDIDATE"
    if total >= 55:
        return "WATCH"
    return "FILTERED_OUT"

if __name__ == "__main__":
    example = Metrics(22, 16, 15, 13, 7, 8)
    result = score(example)
    print({"score": result, "label": label(result)})
