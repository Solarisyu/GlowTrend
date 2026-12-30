
import pytest

from app.tools import schema_tools


def test_get_database_schema(monkeypatch):
    """测试 Schema 信息能否正确整合"""

    def mock_query(sql, params=None):

        if "c.relname" in sql and "c.relkind" in sql and "pg_get_viewdef" not in sql:
            return [
                ("brands", "r"),
                ("products", "r"),
                ("product_review_stats", "v"),
            ]

        if "information_schema.columns" in sql:
            return [
                ("brands", "brand_id", "integer",
                 "int4", "NO", 1, None),

                ("products", "product_id",
                 "character varying", "varchar",
                 "NO", 1, None),

                ("product_review_stats", "product_id",
                 "character varying", "varchar",
                 "YES", 1, None),
            ]

        if "FROM pg_constraint con" in sql:
            return [
                (
                    "brands",
                    "p",
                    "brands_pkey",
                    ["brand_id"],
                    "PRIMARY KEY (brand_id)",
                ),
                (
                    "products",
                    "f",
                    "fk_products_brand",
                    ["brand_id"],
                    "FOREIGN KEY (brand_id) REFERENCES brands(brand_id)",
                ),
            ]

        if "pg_get_viewdef" in sql:
            return [
                (
                    "product_review_stats",
                    "v",
                    "SELECT product_id FROM products",
                )
            ]

        raise AssertionError("出现未预期的 SQL 查询")

    monkeypatch.setattr(
        schema_tools,
        "execute_read_query",
        mock_query,
    )

    result = schema_tools.get_database_schema()

    assert result["relation_count"] == 3
    assert result["table_count"] == 2
    assert result["view_count"] == 1

    brands = result["relations"][0]

    assert brands["name"] == "brands"
    assert brands["primary_key"] == ["brand_id"]

    products = result["relations"][1]

    assert len(products["foreign_keys"]) == 1

    view = result["relations"][2]

    assert view["type"] == "view"
    assert view["view_definition"] is not None


def test_get_database_schema_empty(monkeypatch):
    """测试不存在数据表的 Schema"""

    monkeypatch.setattr(
        schema_tools,
        "execute_read_query",
        lambda sql, params=None: [],
    )

    result = schema_tools.get_database_schema()

    assert result["relation_count"] == 0
    assert result["relations"] == []


def test_get_database_schema_rejects_invalid_name():
    """测试 Schema 名称校验"""

    with pytest.raises(ValueError):
        schema_tools.get_database_schema(
            "public; DROP TABLE reviews"
        )


def test_get_database_schema_column_metadata(monkeypatch):
    """测试字段元数据"""

    def mock_query(sql, params=None):

        if "c.relname" in sql and "c.relkind" in sql and "pg_get_viewdef" not in sql:
            return [("brands", "r")]

        if "information_schema.columns" in sql:
            return [
                (
                    "brands",
                    "brand_id",
                    "integer",
                    "int4",
                    "NO",
                    1,
                    None,
                )
            ]

        return []

    monkeypatch.setattr(
        schema_tools,
        "execute_read_query",
        mock_query,
    )

    result = schema_tools.get_database_schema()

    column = result["relations"][0]["columns"][0]

    assert column["name"] == "brand_id"
    assert column["data_type"] == "integer"
    assert column["nullable"] is False


def test_get_database_schema_column_counts(monkeypatch):
    """测试字段总数、可空字段和非空字段统计"""

    def mock_query(sql, params=None):
        if (
            "c.relname" in sql
            and "c.relkind" in sql
            and "pg_get_viewdef" not in sql
        ):
            return [("reviews", "r")]

        if "information_schema.columns" in sql:
            return [
                ("reviews", "review_id", "bigint",
                 "int8", "NO", 1, None),
                ("reviews", "is_recommended", "boolean",
                 "bool", "YES", 2, None),
                ("reviews", "rating", "smallint",
                 "int2", "NO", 3, None),
            ]

        return []

    monkeypatch.setattr(
        schema_tools,
        "execute_read_query",
        mock_query,
    )

    result = schema_tools.get_database_schema()
    relation = result["relations"][0]

    assert relation["column_count"] == 3
    assert relation["nullable_column_count"] == 1
    assert relation["not_nullable_column_count"] == 2
