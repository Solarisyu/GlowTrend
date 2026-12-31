
from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.tools import text_to_sql


# ==========================================
# 1. 模拟数据库 Schema
# ==========================================

FAKE_SCHEMA = {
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
            "view_definition": None,
        },
        {
            "name": "products",
            "type": "table",
            "columns": [
                {
                    "name": "product_id",
                    "data_type": "character varying",
                    "nullable": False,
                },
                {
                    "name": "product_name",
                    "data_type": "text",
                    "nullable": False,
                },
                {
                    "name": "price_usd",
                    "data_type": "numeric",
                    "nullable": False,
                },
            ],
            "primary_key": ["product_id"],
            "foreign_keys": [],
            "view_definition": None,
        },
        {
            "name": "reviews",
            "type": "table",
            "columns": [
                {
                    "name": "review_id",
                    "data_type": "bigint",
                    "nullable": False,
                },
                {
                    "name": "product_id",
                    "data_type": "character varying",
                    "nullable": False,
                },
            ],
            "primary_key": ["review_id"],
            "foreign_keys": [],
            "view_definition": None,
        },
    ],
}


# ==========================================
# 2. 模拟单次 LLM 客户端
# ==========================================

def make_fake_client(content):
    """
    模拟 DeepSeek 返回固定 SQL。
    """

    def fake_create(**kwargs):
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=content
                    )
                )
            ]
        )

    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )


# ==========================================
# 3. 模拟多轮 LLM 客户端
# ==========================================

def make_sequence_client(contents):
    """
    按顺序返回不同的 SQL。

    用于模拟：
    第一次生成错误 SQL；
    第二次根据错误反馈重新生成 SQL。
    """

    calls = {
        "count": 0,
        "requests": [],
    }

    def fake_create(**kwargs):

        calls["requests"].append(kwargs)

        index = min(
            calls["count"],
            len(contents) - 1,
        )

        content = contents[index]

        calls["count"] += 1

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=content
                    )
                )
            ]
        )

    client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )

    return client, calls


# ==========================================
# 4. Schema 上下文测试
# ==========================================

def test_build_schema_context():

    context, allowed = text_to_sql.build_schema_context(
        FAKE_SCHEMA
    )

    assert "products" in allowed
    assert "reviews" in allowed
    assert "brands" in allowed

    product = next(
        item for item in context["relations"]
        if item["name"] == "products"
    )

    assert "price_usd" in [
        column["name"]
        for column in product["columns"]
    ]


# ==========================================
# 5. SQL 正常生成测试
# ==========================================

def test_generate_sql_success(monkeypatch):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client = make_fake_client(
        "SELECT product_name, price_usd "
        "FROM products WHERE price_usd > 100 LIMIT 10"
    )

    result = text_to_sql.generate_sql(
        "查询价格高于100美元的产品",
        client=fake_client,
    )

    assert result["validated"] is True
    assert result["security_validated"] is True
    assert result["business_validated"] is True

    assert result["schema"] == "public"

    assert "products" in result["allowed_relations"]
    assert "price_usd" in result["sql"]

    assert result["generation_attempts"] == 1
    assert result["retry_count"] == 0


# ==========================================
# 6. Markdown SQL 代码块兼容测试
# ==========================================

def test_generate_sql_accepts_markdown_fence(monkeypatch):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client = make_fake_client(
        "```sql\nSELECT * FROM brands LIMIT 5\n```"
    )

    result = text_to_sql.generate_sql(
        "查询品牌",
        client=fake_client,
    )

    assert result["validated"] is True
    assert result["sql"].startswith("SELECT")


# ==========================================
# 7. SQL 安全校验测试
# ==========================================

@pytest.mark.parametrize("dangerous_sql", [
    "DROP TABLE reviews",
    "DELETE FROM reviews",
    "UPDATE products SET price_usd = 0",
    "SELECT * FROM users",
    "SELECT pg_sleep(100) FROM reviews",
    "SELECT * FROM reviews; DROP TABLE brands",
])

def test_generate_sql_rejects_unsafe_sql(
    monkeypatch,
    dangerous_sql,
):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client = make_fake_client(dangerous_sql)

    with pytest.raises(ValueError):

        text_to_sql.generate_sql(
            "查询数据库",
            client=fake_client,
            max_retries=0,
        )


# ==========================================
# 8. 空用户问题测试
# ==========================================

def test_generate_sql_rejects_empty_question():

    with pytest.raises(ValueError):

        text_to_sql.generate_sql("")


# ==========================================
# 9. 空数据库 Schema 测试
# ==========================================

def test_generate_sql_rejects_empty_schema(monkeypatch):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: {
            "schema": "public",
            "relations": [],
        },
    )

    fake_client = make_fake_client(
        "SELECT * FROM brands"
    )

    with pytest.raises(ValueError):

        text_to_sql.generate_sql(
            "查询品牌",
            client=fake_client,
        )


# ==========================================
# 10. SQL 安全错误自动纠错测试
# ==========================================

def test_generate_sql_retries_after_security_error(monkeypatch):
    """
    第一次生成非法表名；
    第二次生成正确 SQL；
    验证 Agent 能否自动修复。
    """

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client, calls = make_sequence_client([
        "SELECT * FROM users",
        "SELECT * FROM products LIMIT 5",
    ])

    result = text_to_sql.generate_sql(
        "查询前五个产品",
        client=fake_client,
    )

    assert result["validated"] is True

    assert result["security_validated"] is True
    assert result["business_validated"] is True

    assert result["generation_attempts"] == 2
    assert result["retry_count"] == 1

    assert calls["count"] == 2

    # 检查第二次调用是否收到了纠错提示
    correction_prompt = (
        calls["requests"][1]["messages"][-1]["content"]
    )

    assert "SQL 安全校验" in correction_prompt
    assert "不允许访问数据表" in correction_prompt

    assert (
        result["correction_history"][0]["stage"]
        == "SQL 安全校验"
    )


# ==========================================
# 11. SQL 业务错误自动纠错测试
# ==========================================

def test_generate_sql_retries_after_business_error(monkeypatch):
    """
    第一次直接 AVG 产品级平均评分；
    第二次改为 AVG 原始评论评分；
    验证业务规则纠错。
    """

    schema = deepcopy(FAKE_SCHEMA)

    # 增加产品评论统计视图
    schema["relations"].append({
        "name": "product_review_stats",
        "type": "view",
        "columns": [
            {
                "name": "product_id",
                "data_type": "character varying",
                "nullable": True,
            },
            {
                "name": "actual_average_rating",
                "data_type": "numeric",
                "nullable": True,
            },
            {
                "name": "actual_review_count",
                "data_type": "bigint",
                "nullable": True,
            },
        ],
        "primary_key": [],
        "foreign_keys": [],
        "unique_constraints": [],
        "view_definition": "SELECT product_id FROM products",
    })

    # 增加原始评论评分字段
    reviews = next(
        item for item in schema["relations"]
        if item["name"] == "reviews"
    )

    reviews["columns"].append({
        "name": "rating",
        "data_type": "smallint",
        "nullable": False,
    })

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: schema,
    )

    fake_client, calls = make_sequence_client([
        """
        SELECT AVG(prs.actual_average_rating)
        FROM product_review_stats prs
        """,
        """
        SELECT AVG(r.rating)
        FROM reviews r
        """,
    ])

    result = text_to_sql.generate_sql(
        "计算全部评论的平均评分",
        client=fake_client,
    )

    assert result["validated"] is True

    assert result["security_validated"] is True
    assert result["business_validated"] is True

    assert result["generation_attempts"] == 2
    assert result["retry_count"] == 1

    assert "AVG(r.rating)" in result["sql"]

    assert calls["count"] == 2

    correction_prompt = (
        calls["requests"][1]["messages"][-1]["content"]
    )

    assert "SQL 业务规则校验" in correction_prompt
    assert "业务口径错误" in correction_prompt

    assert (
        result["correction_history"][0]["stage"]
        == "SQL 业务规则校验"
    )


# ==========================================
# 12. 最大重试次数限制测试
# ==========================================

def test_generate_sql_stops_after_max_retries(monkeypatch):
    """
    连续生成不安全 SQL；
    最多执行三次；
    达到最大重试次数后必须停止。
    """

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client, calls = make_sequence_client([
        "SELECT * FROM users",
    ])

    with pytest.raises(
        ValueError,
        match="3 次尝试后仍未通过校验",
    ):

        text_to_sql.generate_sql(
            "查询数据库",
            client=fake_client,
            max_retries=2,
        )

    assert calls["count"] == 3


# ==========================================
# 13. 自定义重试次数测试
# ==========================================

def test_generate_sql_respects_custom_max_retries(monkeypatch):
    """
    设置 max_retries=1；
    应最多生成两次。
    """

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client, calls = make_sequence_client([
        "SELECT * FROM users",
    ])

    with pytest.raises(
        ValueError,
        match="2 次尝试后仍未通过校验",
    ):

        text_to_sql.generate_sql(
            "查询数据库",
            client=fake_client,
            max_retries=1,
        )

    assert calls["count"] == 2


# ==========================================
# 14. 非法重试参数测试
# ==========================================

@pytest.mark.parametrize("invalid_retries", [
    -1,
    6,
    1.5,
    "2",
    True,
])

def test_generate_sql_rejects_invalid_max_retries(
    invalid_retries,
):

    with pytest.raises(
        ValueError,
        match="max_retries",
    ):

        text_to_sql.generate_sql(
            "查询品牌",
            max_retries=invalid_retries,
        )


# ==========================================
# 15. 字段存在性校验
# ==========================================

def test_generate_sql_returns_allowed_columns(monkeypatch):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client = make_fake_client(
        "SELECT product_name, price_usd "
        "FROM products WHERE price_usd > 100 LIMIT 10"
    )

    result = text_to_sql.generate_sql(
        "查询价格高于100美元的产品",
        client=fake_client,
    )

    assert "price_usd" in result["allowed_columns"]["products"]
    assert "brand_name" in result["allowed_columns"]["brands"]


def test_generate_sql_rejects_unknown_column_without_retry(
    monkeypatch,
):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client = make_fake_client(
        "SELECT not_exists FROM products LIMIT 5"
    )

    with pytest.raises(ValueError, match="字段校验失败"):
        text_to_sql.generate_sql(
            "查询产品",
            client=fake_client,
            max_retries=0,
        )


def test_generate_sql_retries_after_unknown_column_error(
    monkeypatch,
):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    fake_client, calls = make_sequence_client([
        "SELECT not_exists FROM products LIMIT 5",
        "SELECT product_name FROM products LIMIT 5",
    ])

    result = text_to_sql.generate_sql(
        "查询前五个产品",
        client=fake_client,
    )

    assert result["generation_attempts"] == 2
    assert result["retry_count"] == 1
    assert result["validated"] is True

    correction_prompt = (
        calls["requests"][1]["messages"][-1]["content"]
    )
    assert "字段校验失败" in correction_prompt
    assert (
        result["correction_history"][0]["stage"]
        == "SQL 安全校验"
    )


def test_generate_sql_accepts_cte_alias_and_subquery(monkeypatch):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: FAKE_SCHEMA,
    )

    sql = """
    WITH product_totals AS (
        SELECT
            p.product_id,
            p.product_name,
            COUNT(r.review_id) AS review_count
        FROM products p
        LEFT JOIN reviews r
            ON p.product_id = r.product_id
        GROUP BY
            p.product_id,
            p.product_name
    )
    SELECT
        t.product_name,
        t.review_count
    FROM product_totals t
    WHERE t.review_count > 0
    ORDER BY t.review_count DESC
    LIMIT 5
    """

    fake_client = make_fake_client(sql)

    result = text_to_sql.generate_sql(
        "评论最多的五个产品",
        client=fake_client,
    )

    assert result["validated"] is True
    assert result["security_validated"] is True


# ==========================================
# 16. 品牌产品数量口径
# ==========================================

BRAND_PRODUCT_REVIEW_SCHEMA = {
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
        {
            "name": "products",
            "type": "table",
            "columns": [
                {
                    "name": "product_id",
                    "data_type": "character varying",
                    "nullable": False,
                },
                {
                    "name": "brand_id",
                    "data_type": "integer",
                    "nullable": False,
                },
                {
                    "name": "product_name",
                    "data_type": "text",
                    "nullable": False,
                },
            ],
            "primary_key": ["product_id"],
            "foreign_keys": [],
            "unique_constraints": [],
            "view_definition": None,
        },
        {
            "name": "reviews",
            "type": "table",
            "columns": [
                {
                    "name": "review_id",
                    "data_type": "bigint",
                    "nullable": False,
                },
                {
                    "name": "product_id",
                    "data_type": "character varying",
                    "nullable": False,
                },
                {
                    "name": "rating",
                    "data_type": "smallint",
                    "nullable": False,
                },
            ],
            "primary_key": ["review_id"],
            "foreign_keys": [],
            "unique_constraints": [],
            "view_definition": None,
        },
    ],
}


def test_text_to_sql_prompt_defines_product_count_semantics():

    prompt = text_to_sql.SYSTEM_PROMPT

    assert "product_count" in prompt
    assert "包括没有任何评论的产品" in prompt
    assert "LEFT JOIN products" in prompt
    assert "LEFT JOIN reviews" in prompt
    assert "COUNT(DISTINCT p.product_id)" in prompt
    assert "COUNT(r.review_id)" in prompt
    assert "AVG(r.rating)" in prompt
    assert (
        "COUNT(DISTINCT CASE WHEN r.review_id IS NOT NULL"
        in prompt
    )
    assert "禁止使用 INNER JOIN reviews" in prompt

    # 原有业务规则继续保留。
    assert "recommendation_rate_pct" in prompt
    assert "recommendation_coverage_pct" in prompt
    assert "actual_average_rating * actual_review_count" in prompt
    assert "2008-08-28 至 2023-03-21" in prompt


def test_generate_sql_retries_inner_join_until_left_join(
    monkeypatch,
):

    monkeypatch.setattr(
        text_to_sql,
        "get_database_schema",
        lambda schema_name: BRAND_PRODUCT_REVIEW_SCHEMA,
    )

    wrong_sql = """
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count,
        COUNT(r.review_id) AS review_count,
        AVG(r.rating) AS avg_rating
    FROM brands b
    JOIN products p ON b.brand_id = p.brand_id
    JOIN reviews r ON p.product_id = r.product_id
    GROUP BY b.brand_id, b.brand_name
    """

    corrected_sql = """
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count,
        COUNT(r.review_id) AS review_count,
        AVG(r.rating) AS avg_rating
    FROM brands b
    LEFT JOIN products p ON b.brand_id = p.brand_id
    LEFT JOIN reviews r ON p.product_id = r.product_id
    GROUP BY b.brand_id, b.brand_name
    """

    fake_client, calls = make_sequence_client([
        wrong_sql,
        corrected_sql,
    ])

    result = text_to_sql.generate_sql(
        "统计每个品牌的产品数量、评论数量和平均评分",
        client=fake_client,
    )

    assert result["generation_attempts"] == 2
    assert result["retry_count"] == 1
    assert result["validated"] is True
    assert "LEFT JOIN reviews" in result["sql"]

    correction_prompt = (
        calls["requests"][1]["messages"][-1]["content"]
    )
    assert "product_count" in correction_prompt
    assert "INNER JOIN reviews" in correction_prompt
    assert (
        result["correction_history"][0]["stage"]
        == "SQL 业务规则校验"
    )
