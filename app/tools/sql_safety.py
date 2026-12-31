
import re

import sqlglot
from sqlglot import exp
from sqlglot.optimizer.qualify import qualify


DEFAULT_SCHEMA = "public"

ALLOWED_RELATIONS = {
    "brands",
    "products",
    "reviews",
    "product_review_stats",
}

QUERY_ROOTS = {
    "select",
    "union",
    "intersect",
    "except",
}

FORBIDDEN_NODE_KEYS = {
    "insert", "update", "delete", "merge",
    "create", "drop", "alter", "truncate",
    "into", "lock", "copy", "command",
    "transaction", "commit", "rollback",
    "set", "use", "grant", "revoke",
    "call", "execute", "vacuum", "analyze",
    "attach", "detach", "pragma",
}

DANGEROUS_FUNCTIONS = {
    "pg_sleep",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_stat_file",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_notify",
    "pg_advisory_lock",
    "pg_advisory_xact_lock",
    "set_config",
    "nextval",
    "setval",
    "lo_import",
    "lo_export",
    "dblink",
    "dblink_exec",
    # 可执行任意 SQL 文本 / 读取全局系统信息的函数
    "query_to_xml",
    "query_to_xmlschema",
    "query_to_xml_and_xmlschema",
    "table_to_xml",
    "table_to_xmlschema",
    "table_to_xml_and_xmlschema",
    "schema_to_xml",
    "schema_to_xmlschema",
    "schema_to_xml_and_xmlschema",
    "database_to_xml",
    "database_to_xmlschema",
    "database_to_xml_and_xmlschema",
    "cursor_to_xml",
    "cursor_to_xmlschema",
    "current_setting",
    "current_database",
    "current_schema",
    "current_schemas",
    "current_user",
    "session_user",
    "version",
    "current_version",
    "inet_server_addr",
    "inet_server_port",
    "inet_client_addr",
    "inet_client_port",
}

# PostgreSQL 系统管理函数统一使用 pg_ 前缀（如 pg_terminate_backend）。
# 业务分析不需要调用这些函数，直接按前缀拒绝。
DANGEROUS_FUNCTION_PREFIXES = ("pg_",)

MAX_SQL_LENGTH = 10000


def identifier_name(node):
    """获取 SQL 标识符名称，保留双引号标识符的大小写。"""

    if not isinstance(node, exp.Identifier):
        return None

    name = str(node.this)

    if node.args.get("quoted"):
        return name

    return name.lower()


def validate_readonly_sql(
    sql,
    schema_name=DEFAULT_SCHEMA,
    allowed_relations=None,
    allowed_columns=None,
):
    """
    验证 SQL 是否为安全的只读查询。

    检查：
    1. SQL 长度
    2. PostgreSQL 语法
    3. 单条 SQL 限制
    4. 只允许 SELECT / UNION 等查询
    5. 禁止写操作和锁操作
    6. 禁止危险函数
    7. 限制 Schema
    8. 限制数据表和视图
    9. 当提供字段元数据时，校验引用的字段真实存在

    allowed_columns:
        None：跳过字段存在性校验（仅用于没有 Schema 元数据的兼容场景）。
        dict：{表名: [字段名, ...]}，必须覆盖 SQL 中引用的所有真实表字段。
        动态查询链路应始终传入该参数。
    """

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("SQL 不能为空")

    sql = sql.strip()

    if len(sql) > MAX_SQL_LENGTH:
        raise ValueError("SQL 超过最大长度限制")

    if (
        not isinstance(schema_name, str)
        or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*",
            schema_name,
        )
    ):
        raise ValueError("非法 Schema 名称")

    allowed = (
        ALLOWED_RELATIONS
        if allowed_relations is None
        else {str(name).lower() for name in allowed_relations}
    )

    # 1. PostgreSQL AST 解析
    try:
        statements = sqlglot.parse(
            sql,
            read="postgres",
        )
    except Exception as exc:
        raise ValueError(
            f"SQL 语法解析失败: {exc}"
        ) from exc

    statements = [
        item for item in statements
        if item is not None
    ]

    # 2. 只允许单条 SQL
    if len(statements) != 1:
        raise ValueError("只允许执行一条 SQL")

    tree = statements[0]

    # 3. 只允许查询语句
    if tree.key not in QUERY_ROOTS:
        raise ValueError("只允许 SELECT 查询")

    # 4. 检查危险 AST 节点和函数
    for node in tree.walk():

        if node.key in FORBIDDEN_NODE_KEYS:
            raise ValueError(
                f"检测到禁止的 SQL 操作: {node.key}"
            )

        if isinstance(node, exp.Func):

            if isinstance(node, exp.Anonymous):
                function_name = node.name.lower()
            else:
                function_name = node.sql_name().lower()

            if function_name in DANGEROUS_FUNCTIONS:
                raise ValueError(
                    f"禁止调用危险函数: {function_name}"
                )

            if function_name.startswith(
                DANGEROUS_FUNCTION_PREFIXES
            ):
                raise ValueError(
                    f"禁止调用数据库系统函数: {function_name}"
                )

    # 5. 收集 CTE 名称
    cte_names = set()

    for cte in tree.find_all(exp.CTE):

        alias = cte.args.get("alias")

        if alias is not None:
            name = identifier_name(
                alias.args.get("this")
            )

            if name:
                cte_names.add(name)

    # 6. 检查所有表和视图引用
    base_table_count = 0

    for table in tree.find_all(exp.Table):

        table_identifier = table.args.get("this")

        if not isinstance(table_identifier, exp.Identifier):
            raise ValueError("不允许使用表值函数")

        # 禁止跨数据库访问
        if table.args.get("catalog") is not None:
            raise ValueError("禁止跨数据库访问")

        # 限制 Schema
        db_node = table.args.get("db")

        if db_node is not None:

            db_name = identifier_name(db_node)

            if db_name not in {
                schema_name,
                schema_name.lower(),
            }:
                raise ValueError(
                    f"不允许访问 Schema: {db_name}"
                )

        table_name = identifier_name(table_identifier)

        # CTE 临时名称不属于真实数据库表
        if db_node is None and table_name in cte_names:
            continue

        # 限制真实表名
        if table_name not in allowed:
            raise ValueError(
                f"不允许访问数据表: {table_name}"
            )

        base_table_count += 1

    # 7. 禁止不访问业务数据表的查询
    if base_table_count == 0:
        raise ValueError("SQL 必须查询允许的业务数据表")

    # 8. 字段存在性校验
    # 使用 sqlglot 的 qualify 解析 CTE、表别名、子查询和输出列别名，
    # 再以真实 Schema 字段映射逐列解析。未提供的字段会被拒绝。
    if allowed_columns is not None:

        if not isinstance(allowed_columns, dict):
            raise ValueError(
                "字段元数据格式必须为表名到字段列表的映射"
            )

        column_schema = {}

        for relation_name, columns in allowed_columns.items():

            normalized_relation = str(
                relation_name
            ).lower()

            # 只使用当前白名单内的数据表，避免元数据被用来放宽表限制。
            if normalized_relation not in allowed:
                continue

            if isinstance(columns, dict):
                column_names = list(columns.keys())
            else:
                column_names = list(columns or [])

            column_schema[normalized_relation] = {
                str(column_name): "TEXT"
                for column_name in column_names
                if str(column_name).strip()
            }

        if not column_schema:
            raise ValueError(
                "SQL 字段校验失败：缺少可用的字段元数据"
            )

        try:
            qualify(
                tree.copy(),
                schema=column_schema,
                db=schema_name,
                validate_qualify_columns=True,
            )
        except Exception as exc:
            raise ValueError(
                f"SQL 字段校验失败: {exc}"
            ) from exc

    return sql
