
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
