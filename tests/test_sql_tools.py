
from types import SimpleNamespace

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


# ==========================================
# 7. 通用只读执行层：字段名、超时与截断
# ==========================================

class FakeCursor:

    def __init__(self, columns, rows):
        self.description = [
            SimpleNamespace(name=column)
            for column in columns
        ]
        self._rows = list(rows)
        self.executions = []
        self.fetchmany_sizes = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, sql, params=None):
        self.executions.append((sql, params))

    def fetchall(self):
        return list(self._rows)

    def fetchmany(self, size):
        self.fetchmany_sizes.append(size)
        return list(self._rows[:size])


class FakeConnection:

    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def cursor(self):
        return self._cursor


def make_fake_connection(monkeypatch, columns, rows):

    cursor = FakeCursor(columns, rows)

    monkeypatch.setattr(
        sql_tools,
        "get_connection",
        lambda: FakeConnection(cursor),
    )

    return cursor


def test_execute_read_query_with_columns_uses_readonly_transaction(
    monkeypatch,
):

    cursor = make_fake_connection(
        monkeypatch,
        ["brand_name"],
        [("A",), ("B",)],
    )

    result = sql_tools.execute_read_query_with_columns(
        "SELECT brand_name FROM brands",
        max_rows=10,
    )

    assert result["columns"] == ["brand_name"]
    assert result["rows"] == [("A",), ("B",)]
    assert result["row_count"] == 2
    assert result["truncated"] is False
    assert result["row_limit"] == 10
    assert (
        result["statement_timeout_ms"]
        == sql_tools.STATEMENT_TIMEOUT_MS
    )

    assert cursor.executions[0] == (
        "SET TRANSACTION READ ONLY",
        None,
    )
    assert cursor.executions[1][0] == (
        "SET LOCAL statement_timeout = '30000ms'"
    )
    assert cursor.executions[2] == (
        "SELECT brand_name FROM brands",
        None,
    )


def test_execute_read_query_with_columns_marks_truncation(
    monkeypatch,
):

    cursor = make_fake_connection(
        monkeypatch,
        ["brand_name"],
        [("A",), ("B",), ("C",)],
    )

    result = sql_tools.execute_read_query_with_columns(
        "SELECT brand_name FROM brands",
        max_rows=2,
    )

    assert result["rows"] == [("A",), ("B",)]
    assert result["row_count"] == 2
    assert result["row_limit"] == 2
    assert result["truncated"] is True
    assert cursor.fetchmany_sizes == [3]


def test_execute_read_query_with_columns_not_truncated_at_limit(
    monkeypatch,
):

    cursor = make_fake_connection(
        monkeypatch,
        ["brand_name"],
        [("A",), ("B",)],
    )

    result = sql_tools.execute_read_query_with_columns(
        "SELECT brand_name FROM brands",
        max_rows=2,
    )

    assert result["rows"] == [("A",), ("B",)]
    assert result["truncated"] is False
    assert cursor.fetchmany_sizes == [3]


@pytest.mark.parametrize(
    "max_rows",
    [0, -1, 1001, 1.5, "2", True],
)
def test_execute_read_query_with_columns_rejects_invalid_limit(
    monkeypatch,
    max_rows,
):

    monkeypatch.setattr(
        sql_tools,
        "get_connection",
        lambda: (_ for _ in ()).throw(
            AssertionError("参数非法时不应连接数据库")
        ),
    )

    with pytest.raises(ValueError, match="max_rows"):
        sql_tools.execute_read_query_with_columns(
            "SELECT brand_name FROM brands",
            max_rows=max_rows,
        )


def test_execute_read_query_keeps_row_list_behavior(monkeypatch):

    cursor = make_fake_connection(
        monkeypatch,
        ["brand_name"],
        [("A",), ("B",)],
    )

    result = sql_tools.execute_read_query(
        "SELECT brand_name FROM brands"
    )

    assert result == [("A",), ("B",)]
    assert cursor.executions[0][0] == "SET TRANSACTION READ ONLY"
    assert cursor.executions[1][0] == (
        "SET LOCAL statement_timeout = '30000ms'"
    )
