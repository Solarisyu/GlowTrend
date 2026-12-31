
from types import SimpleNamespace

import pytest

from app.tools import natural_language_query as nlq
from app.tools import text_to_sql


GOOD_SQL = """
SELECT
    b.brand_name,
    COUNT(r.review_id) AS review_count
FROM brands b
JOIN products p
    ON b.brand_id = p.brand_id
JOIN reviews r
    ON p.product_id = r.product_id
GROUP BY
    b.brand_id,
    b.brand_name
ORDER BY review_count DESC
LIMIT 5
"""

ALLOWED_COLUMNS = {
    "brands": ["brand_id", "brand_name"],
    "products": ["product_id", "brand_id"],
    "reviews": ["review_id", "product_id"],
    "product_review_stats": [
        "product_id",
        "actual_average_rating",
        "actual_review_count",
    ],
}


def make_generation(sql=GOOD_SQL, **overrides):
    result = {
        "sql": sql,
        "schema": "public",
        "validated": True,
        "security_validated": True,
        "business_validated": True,
        "allowed_relations": [
            "brands",
            "products",
            "reviews",
            "product_review_stats",
        ],
        "allowed_columns": ALLOWED_COLUMNS,
        "generation_attempts": 1,
        "retry_count": 0,
    }
    result.update(overrides)
    return result


def make_execution(
    columns=None,
    rows=None,
    truncated=False,
    row_limit=200,
):
    columns = columns or ["brand_name", "review_count"]
    rows = rows if rows is not None else [("CLINIQUE", 10)]
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "row_limit": row_limit,
        "truncated": truncated,
        "statement_timeout_ms": 30000,
    }


def test_query_generates_revalidates_and_executes(monkeypatch):

    calls = {}

    def fake_generate_sql(**kwargs):
        calls["generate"] = kwargs
        return make_generation()

    def fake_execute(sql, max_rows, timeout_ms):
        calls["execute"] = {
            "sql": sql,
            "max_rows": max_rows,
            "timeout_ms": timeout_ms,
        }
        return make_execution()

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        fake_generate_sql,
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        fake_execute,
    )

    result = nlq.query_database_natural_language(
        "按评论量列出前5个品牌",
        schema_name="public",
    )

    assert calls["generate"]["question"] == "按评论量列出前5个品牌"
    assert calls["generate"]["schema_name"] == "public"
    assert calls["generate"]["client"] is None

    assert calls["execute"]["sql"] == GOOD_SQL
    assert calls["execute"]["max_rows"] == nlq.DEFAULT_MAX_ROWS
    assert calls["execute"]["timeout_ms"] == nlq.EXECUTION_TIMEOUT_MS

    assert result["sql"] == GOOD_SQL
    assert result["schema"] == "public"
    assert result["columns"] == ["brand_name", "review_count"]
    assert result["rows"] == [
        {"brand_name": "CLINIQUE", "review_count": 10}
    ]
    assert result["row_count"] == 1
    assert result["row_limit"] == nlq.DEFAULT_MAX_ROWS
    assert result["truncated"] is False
    assert result["validation"]["validated"] is True
    assert result["validation"]["security_validated"] is True
    assert result["validation"]["business_validated"] is True
    assert (
        result["validation"]["revalidated_before_execution"]
        is True
    )


def test_generate_failure_prevents_execution(monkeypatch):

    def fake_generate_sql(**kwargs):
        raise ValueError("SQL 未通过校验")

    def fake_execute(**kwargs):
        raise AssertionError("校验失败时不应执行数据库查询")

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        fake_generate_sql,
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        fake_execute,
    )

    with pytest.raises(ValueError, match="未通过校验"):
        nlq.query_database_natural_language("查询品牌")


def test_unvalidated_generation_prevents_execution(monkeypatch):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(
            business_validated=False
        ),
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("不应执行数据库查询")
        ),
    )

    with pytest.raises(ValueError, match="全部校验"):
        nlq.query_database_natural_language("查询品牌")


def test_security_revalidation_blocks_unsafe_sql(monkeypatch):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(
            sql="DELETE FROM reviews",
        ),
    )

    executed = {"called": False}

    def fake_execute(**kwargs):
        executed["called"] = True
        return make_execution()

    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        fake_execute,
    )

    with pytest.raises(ValueError):
        nlq.query_database_natural_language("删除评论")

    assert executed["called"] is False


def test_unknown_column_revalidation_blocks_execution(monkeypatch):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(
            sql="SELECT b.not_exists FROM brands b",
        ),
    )

    executed = {"called": False}

    def fake_execute(**kwargs):
        executed["called"] = True
        return make_execution()

    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        fake_execute,
    )

    with pytest.raises(ValueError, match="字段校验失败"):
        nlq.query_database_natural_language("查询品牌")

    assert executed["called"] is False


def test_business_revalidation_blocks_execution(monkeypatch):

    unsafe_business_sql = (
        "SELECT AVG(prs.actual_average_rating) "
        "FROM product_review_stats prs"
    )

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(
            sql=unsafe_business_sql,
        ),
    )

    executed = {"called": False}

    def fake_execute(**kwargs):
        executed["called"] = True
        return make_execution()

    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        fake_execute,
    )

    with pytest.raises(ValueError, match="产品级平均评分"):
        nlq.query_database_natural_language(
            "计算所有产品的平均评分"
        )

    assert executed["called"] is False


def test_database_execution_error_is_reported(monkeypatch):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(),
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        lambda **kwargs: (_ for _ in ()).throw(
            RuntimeError("connection lost")
        ),
    )

    with pytest.raises(
        RuntimeError,
        match="数据库查询执行失败",
    ):
        nlq.query_database_natural_language("查询品牌")


def test_truncated_flag_and_row_limit_are_returned(monkeypatch):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(),
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        lambda sql, max_rows, timeout_ms: make_execution(
            rows=[("A", 1), ("B", 2)],
            truncated=True,
            row_limit=max_rows,
        ),
    )

    result = nlq.query_database_natural_language(
        "查询品牌",
        max_rows=2,
    )

    assert result["row_limit"] == 2
    assert result["row_count"] == 2
    assert result["truncated"] is True
    assert result["rows"] == [
        {"brand_name": "A", "review_count": 1},
        {"brand_name": "B", "review_count": 2},
    ]


def test_custom_schema_is_forwarded(monkeypatch):

    captured = {}

    def fake_generate_sql(**kwargs):
        captured.update(kwargs)
        return make_generation(schema="analytics")

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        fake_generate_sql,
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        lambda *args, **kwargs: make_execution(),
    )

    result = nlq.query_database_natural_language(
        "  查询品牌  ",
        schema_name="analytics",
    )

    assert captured["question"] == "查询品牌"
    assert captured["schema_name"] == "analytics"
    assert result["schema"] == "analytics"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"question": ""},
        {"question": "   "},
        {"question": "查询品牌", "schema_name": "public; DROP TABLE reviews"},
        {"question": "查询品牌", "schema_name": ""},
        {"question": "查询品牌", "max_rows": 0},
        {"question": "查询品牌", "max_rows": 1001},
        {"question": "查询品牌", "max_rows": "10"},
        {"question": "查询品牌", "max_rows": True},
    ],
)
def test_invalid_tool_arguments_are_rejected(monkeypatch, kwargs):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **value: (_ for _ in ()).throw(
            AssertionError("参数非法时不应生成 SQL")
        ),
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        lambda **value: (_ for _ in ()).throw(
            AssertionError("参数非法时不应执行查询")
        ),
    )

    with pytest.raises(ValueError):
        nlq.query_database_natural_language(**kwargs)


def test_duplicate_column_names_are_disambiguated(monkeypatch):

    monkeypatch.setattr(
        nlq,
        "generate_sql",
        lambda **kwargs: make_generation(),
    )
    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        lambda *args, **kwargs: make_execution(
            columns=["rating", "rating"],
            rows=[(4, 5)],
        ),
    )

    result = nlq.query_database_natural_language("查询评分")

    assert result["columns"] == ["rating", "rating_2"]
    assert result["rows"] == [{"rating": 4, "rating_2": 5}]


def test_real_generate_sql_integration(monkeypatch):

    schema = {
        "schema": "public",
        "relations": [
            {
                "name": "brands",
                "type": "table",
                "columns": [
                    {
                        "name": "brand_id",
                        "data_type": "integer",
                        "nullable": False,
                    },
                    {
                        "name": "brand_name",
                        "data_type": "character varying",
                        "nullable": False,
                    },
                ],
                "primary_key": ["brand_id"],
                "foreign_keys": [],
                "unique_constraints": [],
                "view_definition": None,
            },
        ],
    }

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: schema,
    )

    generated_sql = (
        "SELECT brand_name FROM brands "
        "ORDER BY brand_name LIMIT 5"
    )

    def fake_create(**kwargs):
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=generated_sql
                    )
                )
            ]
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )

    executed = {}

    def fake_execute(sql, max_rows, timeout_ms):
        executed["sql"] = sql
        executed["max_rows"] = max_rows
        executed["timeout_ms"] = timeout_ms
        return make_execution(
            columns=["brand_name"],
            rows=[("A",)],
        )

    monkeypatch.setattr(
        nlq,
        "execute_read_query_with_columns",
        fake_execute,
    )

    result = nlq.query_database_natural_language(
        "列出品牌名称前五名",
        client=fake_client,
    )

    assert executed["sql"] == generated_sql
    assert executed["max_rows"] == nlq.DEFAULT_MAX_ROWS
    assert executed["timeout_ms"] == nlq.EXECUTION_TIMEOUT_MS
    assert result["validation"]["validated"] is True
    assert result["validation"]["security_validated"] is True
    assert result["validation"]["business_validated"] is True
    assert result["rows"] == [{"brand_name": "A"}]
