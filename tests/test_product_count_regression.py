"""品牌产品数量口径回归测试。

使用 sqlite 内存数据库验证正确 SQL 模式的统计语义，
不连接生产 PostgreSQL，也不修改任何业务数据。
"""

import sqlite3


def make_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE brands (
            brand_id INTEGER PRIMARY KEY,
            brand_name TEXT NOT NULL
        );

        CREATE TABLE products (
            product_id TEXT PRIMARY KEY,
            brand_id INTEGER NOT NULL,
            product_name TEXT NOT NULL
        );

        CREATE TABLE reviews (
            review_id INTEGER PRIMARY KEY,
            product_id TEXT NOT NULL,
            rating INTEGER NOT NULL
        );

        INSERT INTO brands (brand_id, brand_name) VALUES
            (1, 'Brand A'),
            (2, 'Brand B');

        INSERT INTO products
            (product_id, brand_id, product_name)
        VALUES
            ('P1', 1, 'Product 1'),
            ('P2', 1, 'Product 2'),
            ('P3', 1, 'Product 3'),
            ('P4', 2, 'Product 4');

        -- P3 和 P4 没有任何评论。
        INSERT INTO reviews (review_id, product_id, rating) VALUES
            (1, 'P1', 5),
            (2, 'P1', 4),
            (3, 'P2', 3);
        """
    )
    return conn


def test_brand_product_count_includes_products_without_reviews():

    conn = make_database()

    try:
        rows = conn.execute(
            """
            SELECT
                b.brand_name,
                COUNT(DISTINCT p.product_id) AS product_count,
                COUNT(r.review_id) AS review_count,
                AVG(r.rating) AS avg_rating
            FROM brands b
            LEFT JOIN products p
                ON p.brand_id = b.brand_id
            LEFT JOIN reviews r
                ON r.product_id = p.product_id
            GROUP BY b.brand_id, b.brand_name
            ORDER BY b.brand_name
            """
        ).fetchall()
    finally:
        conn.close()

    brand_a, brand_b = rows

    # Brand A 有 3 个产品，其中 P3 没有评论，仍应计入 product_count。
    assert brand_a == ("Brand A", 3, 3, 4.0)
    # Brand B 只有一个无评论产品，product_count 为 1，评论数为 0。
    assert brand_b == ("Brand B", 1, 0, None)


def test_actual_review_count_does_not_count_products_without_reviews():

    conn = make_database()

    try:
        rows = conn.execute(
            """
            SELECT
                p.product_id,
                COUNT(r.review_id) AS actual_review_count,
                AVG(r.rating) AS avg_rating
            FROM products p
            LEFT JOIN reviews r
                ON r.product_id = p.product_id
            WHERE p.brand_id = 1
            GROUP BY p.product_id
            ORDER BY p.product_id
            """
        ).fetchall()
    finally:
        conn.close()

    assert rows == [
        ("P1", 2, 4.5),
        ("P2", 1, 3.0),
        ("P3", 0, None),
    ]


def test_average_rating_uses_only_actual_review_records():

    conn = make_database()

    try:
        row = conn.execute(
            """
            SELECT
                b.brand_name,
                AVG(r.rating) AS avg_rating
            FROM brands b
            LEFT JOIN products p
                ON p.brand_id = b.brand_id
            LEFT JOIN reviews r
                ON r.product_id = p.product_id
            WHERE b.brand_id = 1
            GROUP BY b.brand_id, b.brand_name
            """
        ).fetchone()
    finally:
        conn.close()

    # (5 + 4 + 3) / 3 = 4.0，无评论的 P3 不参与评分计算。
    assert row == ("Brand A", 4.0)


def test_conditional_count_only_counts_products_with_reviews():

    conn = make_database()

    try:
        rows = conn.execute(
            """
            SELECT
                b.brand_name,
                COUNT(DISTINCT p.product_id) AS product_count,
                COUNT(DISTINCT CASE
                    WHEN r.review_id IS NOT NULL
                    THEN p.product_id
                END) AS reviewed_product_count
            FROM brands b
            LEFT JOIN products p
                ON p.brand_id = b.brand_id
            LEFT JOIN reviews r
                ON r.product_id = p.product_id
            GROUP BY b.brand_id, b.brand_name
            ORDER BY b.brand_name
            """
        ).fetchall()
    finally:
        conn.close()

    assert rows == [
        ("Brand A", 3, 2),
        ("Brand B", 1, 0),
    ]
