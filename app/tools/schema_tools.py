
import re

from app.tools.sql_tools import execute_read_query


# 只允许合法的 PostgreSQL schema 名称
IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

RELATION_TYPES = {
    "r": "table",
    "p": "partitioned_table",
    "v": "view",
    "m": "materialized_view",
}

CONSTRAINT_TYPES = {
    "p": "primary_key",
    "u": "unique",
    "f": "foreign_key",
}


def get_database_schema(schema_name="public"):
    """
    动态获取 PostgreSQL 数据库 Schema。

    包含：
    1. 数据表和视图
    2. 字段名称、类型和可空性
    3. 主键、唯一约束和外键
    4. 视图 SQL 定义

    只读取数据库元数据，不修改数据。
    """

    if (
        not isinstance(schema_name, str)
        or not IDENTIFIER_PATTERN.fullmatch(schema_name)
    ):
        raise ValueError("非法的 schema 名称")

    # ==========================================
    # 1. 获取数据表和视图
    # ==========================================

    relation_sql = """
        SELECT
            c.relname,
            c.relkind
        FROM pg_class c
        JOIN pg_namespace n
            ON c.relnamespace = n.oid
        WHERE
            n.nspname = %s
            AND c.relkind IN ('r', 'p', 'v', 'm')
        ORDER BY c.relname;
    """

    relation_rows = execute_read_query(
        relation_sql,
        (schema_name,)
    )

    relations = {}

    for name, kind in relation_rows:

        relations[name] = {
            "name": name,
            "type": RELATION_TYPES.get(kind, "unknown"),
            "columns": [],
            "column_count": 0,
            "primary_key": [],
            "unique_constraints": [],
            "foreign_keys": [],
            "constraints": [],
            "view_definition": None,
        }

    # Schema 不存在或没有相关对象
    if not relations:
        return {
            "schema": schema_name,
            "relation_count": 0,
            "table_count": 0,
            "view_count": 0,
            "relations": [],
        }

    # ==========================================
    # 2. 获取字段信息
    # ==========================================

    column_sql = """
        SELECT
            table_name,
            column_name,
            data_type,
            udt_name,
            is_nullable,
            ordinal_position,
            column_default
        FROM information_schema.columns
        WHERE table_schema = %s
        ORDER BY table_name, ordinal_position;
    """

    column_rows = execute_read_query(
        column_sql,
        (schema_name,)
    )

    for row in column_rows:

        (
            table_name,
            column_name,
            data_type,
            udt_name,
            is_nullable,
            ordinal_position,
            column_default,
        ) = row

        if table_name not in relations:
            continue

        relations[table_name]["columns"].append({
            "name": column_name,
            "data_type": data_type,
            "udt_name": udt_name,
            "nullable": is_nullable == "YES",
            "position": ordinal_position,
            "default": column_default,
        })

    # ==========================================
    # 3. 获取主键、唯一约束和外键
    # ==========================================

    constraint_sql = """
        SELECT
            c.relname,
            con.contype,
            con.conname,

            ARRAY(
                SELECT a.attname
                FROM unnest(con.conkey)
                    WITH ORDINALITY AS key(attnum, ord)
                JOIN pg_attribute a
                    ON a.attrelid = c.oid
                    AND a.attnum = key.attnum
                ORDER BY key.ord
            ) AS column_names,

            pg_get_constraintdef(con.oid, true)

        FROM pg_constraint con

        JOIN pg_class c
            ON c.oid = con.conrelid

        JOIN pg_namespace n
            ON n.oid = c.relnamespace

        WHERE
            n.nspname = %s
            AND con.contype IN ('p', 'u', 'f')

        ORDER BY
            c.relname,
            con.contype,
            con.conname;
    """

    constraint_rows = execute_read_query(
        constraint_sql,
        (schema_name,)
    )

    for row in constraint_rows:

        table_name, kind, name, columns, definition = row

        if table_name not in relations:
            continue

        constraint = {
            "name": name,
            "type": CONSTRAINT_TYPES.get(kind, "unknown"),
            "columns": list(columns or []),
            "definition": definition,
        }

        relation = relations[table_name]

        relation["constraints"].append(constraint)

        if kind == "p":
            relation["primary_key"] = list(columns or [])

        elif kind == "u":
            relation["unique_constraints"].append(
                constraint
            )

        elif kind == "f":
            relation["foreign_keys"].append(
                constraint
            )

    # ==========================================
    # 4. 获取视图定义
    # ==========================================

    view_sql = """
        SELECT
            c.relname,
            c.relkind,
            pg_get_viewdef(c.oid, true)

        FROM pg_class c

        JOIN pg_namespace n
            ON n.oid = c.relnamespace

        WHERE
            n.nspname = %s
            AND c.relkind IN ('v', 'm')

        ORDER BY c.relname;
    """

    view_rows = execute_read_query(
        view_sql,
        (schema_name,)
    )

    for name, kind, definition in view_rows:

        if name in relations:
            relations[name]["view_definition"] = definition

    # ==========================================
    # 5. 整理输出
    # ==========================================

    result_relations = list(relations.values())

    for relation in result_relations:
        columns = relation["columns"]

        relation["column_count"] = len(columns)

        relation["nullable_column_count"] = sum(
            1 for column in columns
            if column["nullable"]
        )

        relation["not_nullable_column_count"] = sum(
            1 for column in columns
            if not column["nullable"]
        )

    table_count = sum(
        1 for item in result_relations
        if item["type"] in ("table", "partitioned_table")
    )

    view_count = sum(
        1 for item in result_relations
        if item["type"] in ("view", "materialized_view")
    )

    return {
        "schema": schema_name,
        "relation_count": len(result_relations),
        "table_count": table_count,
        "view_count": view_count,
        "relations": result_relations,
    }
