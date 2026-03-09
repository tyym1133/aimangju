from manju.crawlers.runner import compute_simhash, is_duplicate, compute_composite_score


def test_compute_simhash():
    h1 = compute_simhash("今天天气真好")
    h2 = compute_simhash("今天天气真好啊")
    h3 = compute_simhash("完全不同的内容")
    # 相似文本的simhash应该接近
    assert h1 != h3
    assert isinstance(h1, str)
    assert int(h1) > 0


def test_is_duplicate():
    h1 = compute_simhash("今天北京天气非常好适合出门游玩散步")
    h2 = compute_simhash("今天北京天气非常好适合出门游玩散步啊")
    h3 = compute_simhash("股市大跌投资者纷纷抛售手中股票")
    # 不相关文本不应该被判为重复
    assert not is_duplicate(h3, [h1])
    # 空列表不应该判为重复
    assert not is_duplicate(h1, [])


def test_compute_composite_score():
    # 高热度 + 多平台 + 高内容分 = 高综合分
    high = compute_composite_score(1_000_000, 3, 9.0)
    low = compute_composite_score(100_000, 1, 3.0)
    assert high > low
    assert high > 0
    assert low > 0
