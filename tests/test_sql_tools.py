
import pytest

from app.tools import sql_tools


def test_get_table_counts(monkeypatch):
    """测试数据库表数量查询"""

    expected = [
        ("brands", 100),
        ("products", 500),
        ("reviews", 10000),
    ]

    monkeypatch.setattr(
        sql_tools,
        "execute_read_query",
        lambda sql, params=None: expected,
    )

    result = sql_tools.get_table_counts()

    assert result == expected


def test_get_top_brands_by_reviews(monkeypatch):
    """测试品牌评论量排名"""

    expected = [
        ("CLINIQUE", 179, 49029, 4.25),
    ]

    captured = {}

    def mock_query(sql, params=None):
        captured["sql"] = sql
        captured["params"] = params
        return expected

    monkeypatch.setattr(
        sql_tools,
        "execute_read_query",
        mock_query,
    )

    result = sql_tools.get_top_brands_by_reviews(5)

    assert result == expected
    assert captured["params"] == (5,)
    assert "ORDER BY review_count DESC" in captured["sql"]


def test_get_top_products_by_reviews(monkeypatch):
    """测试产品评论量排名"""

    expected = [
        ("P001", "Test Product", "Test Brand", 29.99, 1000, 4.5),
    ]

    captured = {}

    def mock_query(sql, params=None):
        captured["sql"] = sql
        captured["params"] = params
        return expected

    monkeypatch.setattr(
        sql_tools,
        "execute_read_query",
        mock_query,
    )

    result = sql_tools.get_top_products_by_reviews(5)

    assert result == expected
    assert captured["params"] == (5,)
    assert "ORDER BY review_count DESC" in captured["sql"]


@pytest.mark.parametrize(
    "limit",
    [0, -1, 51, 1.5, "10", None],
)
def test_invalid_brand_limit(limit):
    """测试品牌排名参数校验"""

    with pytest.raises(ValueError):
        sql_tools.get_top_brands_by_reviews(limit)


@pytest.mark.parametrize(
    "limit",
    [0, -1, 51, 1.5, "10", None],
)
def test_invalid_product_limit(limit):
    """测试产品排名参数校验"""

    with pytest.raises(ValueError):
        sql_tools.get_top_products_by_reviews(limit)
