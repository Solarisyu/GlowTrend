"""Agent 动态查询工具：自然语言 -> SQL -> 二次校验 -> 只读执行。"""

import re

from app.tools.sql_safety import validate_readonly_sql
from app.tools.sql_semantic_validation import validate_business_sql
from app.tools.sql_tools import execute_read_query_with_columns
from app.tools.text_to_sql import generate_sql


DEFAULT_SCHEMA = "public"
DEFAULT_MAX_ROWS = 200
EXECUTION_TIMEOUT_MS = 30000

SCHEMA_NAME_PATTERN = re.compile(
    r"^[A-Za-z_][A-Za-z0-9_]*$"
)


def _unique_column_names(columns):
    """列名重复时追加序号，避免转换为 JSON 对象时丢失字段。"""

    used = set()
    result = []

    for column in columns:

        base_name = str(column)
        name = base_name
        suffix = 2

        while name in used:
            name = f"{base_name}_{suffix}"
            suffix += 1

        used.add(name)
        result.append(name)

    return result


def query_database_natural_language(
    question,
    schema_name=DEFAULT_SCHEMA,
    client=None,
    max_rows=DEFAULT_MAX_ROWS,
):
    """
    根据自然语言问题生成、校验并执行只读 SQL。

    执行流程：
    1. generate_sql() 生成 SQL 并完成安全、业务校验（不执行查询）。
    2. 确认生成结果标记为全部校验通过。
    3. 使用生成时取得的 Schema 白名单再次执行安全校验与业务校验。
    4. 仅在全部校验通过后，进入只读事务执行层。
    5. 返回 SQL、字段名、数据行、行数、截断标记和校验状态。
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("question 不能为空")

    if (
        not isinstance(schema_name, str)
        or not SCHEMA_NAME_PATTERN.fullmatch(schema_name)
    ):
        raise ValueError("非法 Schema 名称")

    if (
        type(max_rows) is not int
        or not 1 <= max_rows <= 1000
    ):
        raise ValueError(
            "max_rows 必须是 1 到 1000 之间的整数"
        )

    question = question.strip()

    # 1. 生成 SQL。generate_sql() 只生成和校验，不执行数据库查询。
    generation = generate_sql(
        question=question,
        schema_name=schema_name,
        client=client,
    )

    sql = generation.get("sql")

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("SQL 生成结果无效，拒绝执行")

    # 2. 防御性检查：必须明确标记所有校验均通过。
    required_validation_flags = (
        "validated",
        "security_validated",
        "business_validated",
    )

    if not all(
        generation.get(flag) is True
        for flag in required_validation_flags
    ):
        raise ValueError(
            "SQL 未通过全部校验，拒绝执行"
        )

    allowed_relations = generation.get(
        "allowed_relations"
    )
    allowed_columns = generation.get(
        "allowed_columns"
    )

    if not allowed_relations:
        raise ValueError(
            "SQL 校验结果缺少允许访问的数据表信息，拒绝执行"
        )

    if not allowed_columns:
        raise ValueError(
            "SQL 校验结果缺少允许访问的字段信息，拒绝执行"
        )

    # 3. 执行前再次校验，防止生成结果被篡改或校验标记失真。
    validate_readonly_sql(
        sql,
        schema_name=schema_name,
        allowed_relations=allowed_relations,
        allowed_columns=allowed_columns,
    )

    validate_business_sql(sql)

    # 4. 仅在全部校验通过后执行只读查询。
    try:
        execution = execute_read_query_with_columns(
            sql,
            max_rows=max_rows,
            timeout_ms=EXECUTION_TIMEOUT_MS,
        )
    except Exception as exc:
        raise RuntimeError(
            "数据库查询执行失败："
            f"{type(exc).__name__}: {exc}"
        ) from exc

    columns = _unique_column_names(
        execution.get("columns", [])
    )

    rows = [
        dict(zip(columns, row))
        for row in execution.get("rows", [])
    ]

    return {
        "question": question,
        "schema": schema_name,
        "sql": sql,
        "columns": columns,
        "row_count": len(rows),
        "rows": rows,
        "row_limit": max_rows,
        "truncated": bool(
            execution.get("truncated", False)
        ),
        "validation": {
            "validated": True,
            "security_validated": True,
            "business_validated": True,
            "revalidated_before_execution": True,
            "generation_attempts": generation.get(
                "generation_attempts"
            ),
            "retry_count": generation.get("retry_count"),
        },
    }
