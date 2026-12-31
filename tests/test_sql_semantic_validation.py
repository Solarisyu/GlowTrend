
import pytest

from app.tools.sql_semantic_validation import (
    validate_business_sql,
)


def test_rejects_unweighted_product_average():

    sql = """
    SELECT
        AVG(prs.actual_average_rating)
    FROM product_review_stats prs;
    """

    with pytest.raises(ValueError, match="产品级平均评分"):
        validate_business_sql(sql)


def test_rejects_cast_wrapped_product_average():

    sql = """
    SELECT
        AVG(CAST(prs.actual_average_rating AS NUMERIC))
    FROM product_review_stats prs;
    """

    with pytest.raises(ValueError, match="产品级平均评分"):
        validate_business_sql(sql)


def test_accepts_raw_review_average():

    sql = """
    SELECT AVG(r.rating)
    FROM reviews r;
    """

    assert validate_business_sql(sql) == sql


def test_accepts_product_review_count():

    sql = """
    SELECT SUM(prs.actual_review_count)
    FROM product_review_stats prs;
    """

    assert validate_business_sql(sql) == sql


def test_rejects_empty_sql():

    with pytest.raises(ValueError):
        validate_business_sql("")


def test_accepts_weighted_product_average():

    sql = """
    SELECT
        SUM(
            prs.actual_average_rating * prs.actual_review_count
        ) / NULLIF(SUM(prs.actual_review_count), 0)
    FROM product_review_stats prs;
    """

    assert validate_business_sql(sql) == sql


def test_accepts_per_product_rating_selection():

    sql = """
    SELECT product_id, actual_average_rating
    FROM product_review_stats
    ORDER BY actual_average_rating DESC;
    """

    assert validate_business_sql(sql) == sql


def test_rejects_unweighted_sum_division():

    sql = """
    SELECT
        SUM(prs.actual_average_rating) / COUNT(*)
    FROM product_review_stats prs;
    """

    with pytest.raises(ValueError, match="actual_review_count"):
        validate_business_sql(sql)


def test_rejects_weighted_numerator_with_unweighted_denominator():

    sql = """
    SELECT
        SUM(
            prs.actual_average_rating * prs.actual_review_count
        ) / COUNT(*)
    FROM product_review_stats prs;
    """

    with pytest.raises(ValueError, match="加权分母"):
        validate_business_sql(sql)


# ==========================================
# 品牌产品数量：无评论产品不能被 INNER JOIN 排除
# ==========================================

def test_rejects_inner_join_reviews_for_brand_product_count():

    sql = """
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count,
        COUNT(r.review_id) AS review_count,
        AVG(r.rating) AS avg_rating
    FROM brands b
    JOIN products p ON b.brand_id = p.brand_id
    JOIN reviews r ON p.product_id = r.product_id
    GROUP BY b.brand_id, b.brand_name;
    """

    with pytest.raises(ValueError, match="product_count"):
        validate_business_sql(sql)


def test_rejects_reviews_in_from_for_brand_product_count():

    sql = """
    SELECT
        p.brand_id,
        COUNT(DISTINCT p.product_id) AS product_count
    FROM reviews r
    JOIN products p ON r.product_id = p.product_id
    GROUP BY p.brand_id;
    """

    with pytest.raises(ValueError, match="LEFT JOIN"):
        validate_business_sql(sql)


def test_rejects_inner_join_reviews_in_cte():

    sql = """
    WITH brand_stats AS (
        SELECT
            b.brand_id,
            COUNT(DISTINCT p.product_id) AS product_count
        FROM brands b
        JOIN products p ON b.brand_id = p.brand_id
        JOIN reviews r ON p.product_id = r.product_id
        GROUP BY b.brand_id
    )
    SELECT * FROM brand_stats;
    """

    with pytest.raises(ValueError, match="product_count"):
        validate_business_sql(sql)


def test_rejects_plain_product_count_over_review_cte():

    sql = """
    WITH reviewed_products AS (
        SELECT DISTINCT product_id
        FROM reviews
    )
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count
    FROM brands b
    JOIN products p ON b.brand_id = p.brand_id
    JOIN reviewed_products rp
        ON p.product_id = rp.product_id
    GROUP BY b.brand_id, b.brand_name;
    """

    with pytest.raises(ValueError, match="product_count"):
        validate_business_sql(sql)


def test_accepts_left_join_for_all_product_count():

    sql = """
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count,
        COUNT(r.review_id) AS review_count,
        AVG(r.rating) AS avg_rating
    FROM brands b
    LEFT JOIN products p ON b.brand_id = p.brand_id
    LEFT JOIN reviews r ON p.product_id = r.product_id
    GROUP BY b.brand_id, b.brand_name;
    """

    assert validate_business_sql(sql) == sql


def test_accepts_conditional_reviewed_product_count():

    sql = """
    SELECT
        b.brand_name,
        COUNT(DISTINCT CASE
            WHEN r.review_id IS NOT NULL THEN p.product_id
        END) AS reviewed_product_count
    FROM brands b
    LEFT JOIN products p ON b.brand_id = p.brand_id
    LEFT JOIN reviews r ON p.product_id = r.product_id
    GROUP BY b.brand_id, b.brand_name;
    """

    assert validate_business_sql(sql) == sql


def test_accepts_product_count_without_reviews():

    sql = """
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count
    FROM brands b
    LEFT JOIN products p ON b.brand_id = p.brand_id
    GROUP BY b.brand_id, b.brand_name;
    """

    assert validate_business_sql(sql) == sql


def test_accepts_preaggregated_review_cte_left_joined():

    sql = """
    WITH review_stats AS (
        SELECT
            product_id,
            COUNT(*) AS review_count
        FROM reviews
        GROUP BY product_id
    )
    SELECT
        b.brand_name,
        COUNT(DISTINCT p.product_id) AS product_count,
        COALESCE(SUM(rs.review_count), 0) AS review_count
    FROM brands b
    LEFT JOIN products p ON b.brand_id = p.brand_id
    LEFT JOIN review_stats rs
        ON p.product_id = rs.product_id
    GROUP BY b.brand_id, b.brand_name;
    """

    assert validate_business_sql(sql) == sql


def test_accepts_reviews_only_reviewed_product_count():

    sql = """
    SELECT COUNT(DISTINCT product_id) AS reviewed_product_count
    FROM reviews;
    """

    assert validate_business_sql(sql) == sql
