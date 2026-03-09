"""Phase 2/3 新模块单元测试。"""
from manju.core.analytics import _calc_effectiveness
from manju.crawlers.runner import compute_composite_score


def test_calc_effectiveness():
    score = _calc_effectiveness(1000, 100, 50, 20)
    assert score > 0
    # views*0.4 + likes*0.3 + comments*0.2 + shares*0.1 = 400+30+10+2 = 442
    # 442/100 = 4.42
    assert score == 4.42


def test_calc_effectiveness_zero():
    assert _calc_effectiveness(0, 0, 0, 0) == 0


def test_composite_score_with_boost():
    base = compute_composite_score(1_000_000, 2, 8.0, source_boost=1.0)
    boosted = compute_composite_score(1_000_000, 2, 8.0, source_boost=1.5)
    assert boosted == base * 1.5


def test_composite_score_default_boost():
    # 默认 source_boost=1.0 应该和不传一样
    a = compute_composite_score(500_000, 1, 7.0)
    b = compute_composite_score(500_000, 1, 7.0, source_boost=1.0)
    assert a == b
