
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
