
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


@pytest.mark.parametrize(
    "granularity, expected_expression",
    [
        (
            "year",
            "DATE_TRUNC('year', submission_time)::date",
        ),
        (
            "month",
            "DATE_TRUNC('month', submission_time)::date",
        ),
    ],
)
def test_get_review_trends(monkeypatch, granularity, expected_expression):
    """测试年度和月度评论趋势查询"""

    expected = [
        ("2022-01-01", 1000, 4.35, 850, 150, 1000, 85.0, 100.0),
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

    result = sql_tools.get_review_trends(granularity)

    assert result == expected
    assert captured["params"] is None
    assert expected_expression in captured["sql"]
    assert "GROUP BY period_start" in captured["sql"]
    assert "ORDER BY period_start" in captured["sql"]
    assert "recommendation_coverage_pct" in captured["sql"]
    assert "COUNT(is_recommended)" in captured["sql"]


@pytest.mark.parametrize(
    "granularity",
    [
        "day",
        "week",
        "",
        None,
        1,
        "year'); DROP TABLE reviews; --",
    ],
)
def test_invalid_review_trends_granularity(granularity):
    """测试非法时间粒度，防止非法 SQL 输入"""

    with pytest.raises(ValueError):
        sql_tools.get_review_trends(granularity)
