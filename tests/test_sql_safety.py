
import pytest

from app.tools.sql_safety import validate_readonly_sql


# 1. 合法查询应该通过
@pytest.mark.parametrize("sql", [
    "SELECT brand_name FROM brands LIMIT 10",

    """
    SELECT p.product_name, b.brand_name
    FROM products p
    JOIN brands b ON p.brand_id = b.brand_id
    LIMIT 10
    """,

    """
    WITH brand_counts AS (
        SELECT brand_id, COUNT(*) AS total
        FROM products
        GROUP BY brand_id
    )
    SELECT * FROM brand_counts
    """,
])
def test_valid_select_queries(sql):
    assert validate_readonly_sql(sql)


# 2. 危险 SQL 必须拒绝
@pytest.mark.parametrize("sql", [
    "DROP TABLE reviews",
    "DELETE FROM reviews",
    "UPDATE products SET price_usd = 0",
    "INSERT INTO reviews VALUES (1)",
    "SELECT * FROM users",
    "SELECT * FROM other_schema.reviews",
    "SELECT pg_sleep(100) FROM reviews",
    "SELECT * FROM reviews; DROP TABLE brands",
    "SELECT * INTO backup FROM reviews",
    "SELECT * FROM reviews FOR UPDATE",
    """
    WITH deleted AS (
        DELETE FROM reviews RETURNING *
    )
    SELECT * FROM deleted
    """,
    "SELECT 1",
])
def test_dangerous_queries_are_rejected(sql):
    with pytest.raises(ValueError):
        validate_readonly_sql(sql)


# 3. 输入校验
@pytest.mark.parametrize("sql", [
    "",
    "   ",
])
def test_empty_sql_is_rejected(sql):
    with pytest.raises(ValueError):
        validate_readonly_sql(sql)


def test_invalid_schema_is_rejected():
    with pytest.raises(ValueError):
        validate_readonly_sql(
            "SELECT * FROM reviews",
            schema_name="public; DROP TABLE reviews",
        )


def test_sql_length_limit():
    sql = "SELECT * FROM reviews WHERE " + "a" * 10000

    with pytest.raises(ValueError):
        validate_readonly_sql(sql)


def test_custom_allowed_relations():
    assert validate_readonly_sql(
        "SELECT * FROM brands",
        allowed_relations={"brands"},
    )

    with pytest.raises(ValueError):
        validate_readonly_sql(
            "SELECT * FROM reviews",
            allowed_relations={"brands"},
        )


# ==========================================
# 4. 字段存在性校验（CTE、别名、子查询）
# ==========================================

COLUMN_SCHEMA = {
    "brands": ["brand_id", "brand_name"],
    "products": [
        "product_id",
        "brand_id",
        "product_name",
        "price_usd",
    ],
    "reviews": ["review_id", "product_id", "rating"],
}


@pytest.mark.parametrize("sql", [
    "SELECT b.brand_name FROM brands b",
    "SELECT p.product_name, p.price_usd FROM products p",
    "SELECT * FROM brands",
    "SELECT b.* FROM brands b",
    """
    WITH ranked AS (
        SELECT p.product_name, p.price_usd
        FROM products p
    )
    SELECT r.product_name, r.price_usd
    FROM ranked r
    ORDER BY r.price_usd DESC
    LIMIT 5
    """,
    """
    SELECT x.review_count
    FROM (
        SELECT product_id, COUNT(*) AS review_count
        FROM reviews
        GROUP BY product_id
    ) AS x
    WHERE x.review_count > 10
    """,
    """
    SELECT b.brand_name
    FROM brands b
    WHERE EXISTS (
        SELECT 1
        FROM products p
        WHERE p.brand_id = b.brand_id
    )
    """,
    """
    SELECT b.brand_name
    FROM brands b
    JOIN products p ON b.brand_id = p.brand_id
    JOIN reviews r ON p.product_id = r.product_id
    GROUP BY b.brand_name
    """,
])
def test_columns_resolve_across_cte_alias_and_subquery(sql):
    assert validate_readonly_sql(
        sql,
        allowed_relations=set(COLUMN_SCHEMA),
        allowed_columns=COLUMN_SCHEMA,
    )


@pytest.mark.parametrize("sql", [
    "SELECT b.not_exists FROM brands b",
    "SELECT brand_name FROM brands WHERE not_exists = 1",
    "SELECT x.not_exists FROM (SELECT product_id FROM products) x",
    "SELECT brand_name FROM brands ORDER BY not_exists",
    """
    SELECT b.brand_name
    FROM brands b
    JOIN products p ON b.brand_id = p.missing_column
    """,
    "SELECT 1 FROM brands WHERE brand_id = (SELECT nope FROM products)",
])
def test_unknown_columns_are_rejected(sql):
    with pytest.raises(ValueError, match="字段校验失败"):
        validate_readonly_sql(
            sql,
            allowed_relations=set(COLUMN_SCHEMA),
            allowed_columns=COLUMN_SCHEMA,
        )


def test_column_validation_still_enforces_relation_whitelist():
    with pytest.raises(ValueError):
        validate_readonly_sql(
            "SELECT * FROM other_schema.reviews",
            allowed_relations=set(COLUMN_SCHEMA),
            allowed_columns=COLUMN_SCHEMA,
        )


# ==========================================
# 5. 危险函数与系统函数
# ==========================================

@pytest.mark.parametrize("sql", [
    "SELECT pg_catalog.pg_sleep(1) FROM reviews",
    "SELECT pg_read_file('/etc/passwd') FROM reviews",
    "SELECT pg_terminate_backend(1) FROM reviews",
    "SELECT set_config('a', 'b', false) FROM reviews",
    "SELECT lo_import('/tmp/x') FROM reviews",
    "SELECT current_setting('data_directory') FROM reviews",
    "SELECT version() FROM reviews",
    "SELECT inet_server_addr() FROM reviews",
    "SELECT query_to_xml('select 1', true, false, '') FROM reviews",
])
def test_system_and_dangerous_functions_are_rejected(sql):
    with pytest.raises(ValueError):
        validate_readonly_sql(sql)
