from app.db import get_connection


# ==========================================
# 1. 通用只读 SQL 查询
# ==========================================

STATEMENT_TIMEOUT_MS = 30000
MAX_RESULT_ROWS = 1000


def _run_readonly_query(sql, params, timeout_ms, max_rows=None):
    """
    在 PostgreSQL 只读事务中执行查询，并设置语句超时。

    返回 (columns, rows, truncated)。
    max_rows 为 None 时不限制返回行数。
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute(
                f"SET LOCAL statement_timeout = '{timeout_ms}ms'"
            )
            cur.execute(sql, params)

            columns = [
                (
                    column.name
                    if hasattr(column, "name")
                    else column[0]
                )
                for column in (cur.description or [])
            ]

            if max_rows is None:
                rows = cur.fetchall()
                truncated = False
            else:
                rows = cur.fetchmany(max_rows + 1)
                truncated = len(rows) > max_rows
                if truncated:
                    rows = rows[:max_rows]

            return columns, rows, truncated


def execute_read_query(sql, params=None):
    """执行只读 SQL 查询，并设置 30 秒语句超时。"""
    _, rows, _ = _run_readonly_query(
        sql,
        params,
        STATEMENT_TIMEOUT_MS,
    )
    return rows


def execute_read_query_with_columns(
    sql,
    params=None,
    max_rows=None,
    timeout_ms=STATEMENT_TIMEOUT_MS,
):
    """
    执行只读 SQL，并返回字段名、数据行和截断标记。

    调用前必须已完成 SQL 安全校验与业务校验。
    超过 max_rows 时只返回前 max_rows 行，truncated=True。
    """

    if max_rows is not None:
        if (
            type(max_rows) is not int
            or not 1 <= max_rows <= MAX_RESULT_ROWS
        ):
            raise ValueError(
                f"max_rows 必须是 1 到 {MAX_RESULT_ROWS} 之间的整数"
            )

    if type(timeout_ms) is not int or timeout_ms <= 0:
        raise ValueError("timeout_ms 必须是正整数")

    columns, rows, truncated = _run_readonly_query(
        sql,
        params,
        timeout_ms,
        max_rows=max_rows,
    )

    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "row_limit": max_rows,
        "truncated": truncated,
        "statement_timeout_ms": timeout_ms,
    }


# ==========================================
# 2. 查询数据库表数量
# ==========================================

def get_table_counts():
    """返回 brands、products、reviews 三张表的数据量。"""
    sql = """
        SELECT 'brands' AS table_name, COUNT(*) AS total FROM brands
        UNION ALL
        SELECT 'products' AS table_name, COUNT(*) AS total FROM products
        UNION ALL
        SELECT 'reviews' AS table_name, COUNT(*) AS total FROM reviews;
    """
    return execute_read_query(sql)


# ==========================================
# 3. 品牌评论量排名
# ==========================================

def get_top_brands_by_reviews(limit=10):
    """按评论数量降序返回品牌排名。"""
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("limit 必须是 1 到 50 之间的整数")

    sql = """
        SELECT
            b.brand_name,
            COUNT(DISTINCT p.product_id) AS product_count,
            COUNT(r.review_id) AS review_count,
            ROUND(AVG(r.rating)::numeric, 2) AS avg_rating
        FROM brands b
        LEFT JOIN products p
            ON b.brand_id = p.brand_id
        LEFT JOIN reviews r
            ON p.product_id = r.product_id
        GROUP BY
            b.brand_id,
            b.brand_name
        ORDER BY review_count DESC, b.brand_id
        LIMIT %s;
    """
    return execute_read_query(sql, (limit,))


# ==========================================
# 4. 产品评论量排名
# ==========================================

def get_top_products_by_reviews(limit=10):
    """按评论数量降序返回产品排名。"""
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("limit 必须是 1 到 50 之间的整数")

    sql = """
        SELECT
            p.product_id,
            p.product_name,
            b.brand_name,
            p.price_usd,
            COUNT(r.review_id) AS review_count,
            ROUND(AVG(r.rating)::numeric, 2) AS avg_rating
        FROM products p
        LEFT JOIN brands b
            ON p.brand_id = b.brand_id
        LEFT JOIN reviews r
            ON p.product_id = r.product_id
        GROUP BY
            p.product_id,
            p.product_name,
            b.brand_name,
            p.price_usd
        ORDER BY review_count DESC, p.product_id
        LIMIT %s;
    """
    return execute_read_query(sql, (limit,))


# ==========================================
# 5. 品牌平均评分最高值与最低值
# ==========================================

def get_brand_rating_extremes(
    min_reviews=1,
    top_review_brands=None,
):
    """
    查询符合评论数量门槛的品牌中，平均评分最高和最低的品牌。

    min_reviews:
        品牌最低评论数量，必须是正整数。

    top_review_brands:
        None：分析全库品牌。
        正整数：仅在评论量排名前 N 的品牌中分析。
    """
    if type(min_reviews) is not int or min_reviews < 1:
        raise ValueError("min_reviews 必须是正整数")

    if top_review_brands is not None:
        if (
            type(top_review_brands) is not int
            or not 1 <= top_review_brands <= 50
        ):
            raise ValueError(
                "top_review_brands 必须是 1 到 50 之间的整数"
            )

    sql = """
        WITH brand_stats AS (
            SELECT
                b.brand_id,
                b.brand_name,
                COUNT(DISTINCT p.product_id) AS product_count,
                COUNT(r.review_id) AS review_count,
                AVG(r.rating) AS avg_rating
            FROM brands b
            LEFT JOIN products p
                ON b.brand_id = p.brand_id
            LEFT JOIN reviews r
                ON p.product_id = r.product_id
            GROUP BY
                b.brand_id,
                b.brand_name
            HAVING COUNT(r.review_id) > 0
        ),

        selected_brands AS (
            SELECT *
            FROM brand_stats
            ORDER BY review_count DESC, brand_id
            LIMIT %s
        ),

        eligible_brands AS (
            SELECT *
            FROM selected_brands
            WHERE review_count >= %s
        ),

        highest AS (
            SELECT
                1 AS sort_order,
                'highest' AS rating_type,
                brand_name,
                product_count,
                review_count,
                ROUND(avg_rating::numeric, 4) AS avg_rating
            FROM eligible_brands
            ORDER BY
                avg_rating DESC,
                review_count DESC,
                brand_id
            LIMIT 1
        ),

        lowest AS (
            SELECT
                2 AS sort_order,
                'lowest' AS rating_type,
                brand_name,
                product_count,
                review_count,
                ROUND(avg_rating::numeric, 4) AS avg_rating
            FROM eligible_brands
            ORDER BY
                avg_rating ASC,
                review_count DESC,
                brand_id
            LIMIT 1
        )

        SELECT
            rating_type,
            brand_name,
            product_count,
            review_count,
            avg_rating
        FROM (
            SELECT * FROM highest
            UNION ALL
            SELECT * FROM lowest
        ) AS result
        ORDER BY sort_order;
    """

    return execute_read_query(
        sql,
        (top_review_brands, min_reviews),
    )


# ==========================================
# 6. 本地运行入口
# ==========================================

def get_review_trends(granularity="year"):
    """
    查询评论数量、平均评分和推荐率的时间趋势。

    granularity:
        year：按年统计
        month：按月统计

    推荐率只统计 is_recommended 非空的评论。
    同时返回推荐数据覆盖率。
    """

    if granularity not in ("year", "month"):
        raise ValueError("granularity 必须是 year 或 month")

    # 只允许使用预先定义的 SQL 表达式
    period_expressions = {
        "year": "DATE_TRUNC('year', submission_time)::date",
        "month": "DATE_TRUNC('month', submission_time)::date",
    }

    period_expression = period_expressions[granularity]

    sql = f"""
        SELECT
            {period_expression} AS period_start,

            COUNT(*) AS review_count,

            ROUND(
                AVG(rating)::numeric,
                4
            ) AS avg_rating,

            COUNT(*) FILTER (
                WHERE is_recommended IS TRUE
            ) AS recommended_count,

            COUNT(*) FILTER (
                WHERE is_recommended IS FALSE
            ) AS not_recommended_count,

            COUNT(is_recommended)
                AS recommendation_response_count,

            CASE
                WHEN COUNT(is_recommended) > 0
                THEN ROUND(
                    100.0
                    * COUNT(*) FILTER (
                        WHERE is_recommended IS TRUE
                    )
                    / COUNT(is_recommended),
                    2
                )
                ELSE NULL
            END AS recommendation_rate_pct,

            ROUND(
                100.0 * COUNT(is_recommended)
                / NULLIF(COUNT(*), 0),
                2
            ) AS recommendation_coverage_pct

        FROM reviews

        GROUP BY period_start

        ORDER BY period_start;
    """

    return execute_read_query(sql)

def main():
    print("=" * 65)
    print("GlowTrend Python SQL 查询工具")
    print("=" * 65)

    print("\n一、数据库表数量")
    for name, total in get_table_counts():
        print(f"{name:<15} {total:>12,} 条")

    print("\n二、评论数量 Top 10 品牌")
    for row in get_top_brands_by_reviews(10):
        print(row)

    print("\n三、评论数量 Top 10 产品")
    for row in get_top_products_by_reviews(10):
        print(row)

    print("\n四、评论量前 5 品牌的评分极值")
    for row in get_brand_rating_extremes(
        min_reviews=1000,
        top_review_brands=5,
    ):
        print(row)

    print("\n五、全库评分极值（至少 1000 条评论）")
    for row in get_brand_rating_extremes(min_reviews=1000):
        print(row)

    print("\n" + "=" * 65)
    print("SQL 查询全部成功！")


if __name__ == "__main__":
    main()
