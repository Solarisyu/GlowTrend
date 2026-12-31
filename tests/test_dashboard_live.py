
import os
from datetime import date

import pytest

from app.tools import dashboard_tools as d


pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        os.getenv("RUN_LIVE_DB_TESTS") != "1",
        reason=(
            "真实数据库测试默认跳过；"
            "设置 RUN_LIVE_DB_TESTS=1 后运行"
        ),
    ),
]


def test_live_dashboard_returns_real_database_metrics():

    service = d.DashboardService(
        ttl_seconds=60,
        max_workers=6,
    )

    result = service.get_dashboard(
        brand_limit=10,
        brand_min_reviews=1000,
        product_limit=10,
        product_min_reviews=50,
        trend_granularity="year",
        category_limit=50,
    )

    data = result["data"]
    overview = data["overview"]

    assert overview["brand_count"] == 304
    assert overview["product_count"] == 8494
    assert overview["review_count"] == 1094411
    assert overview["average_rating"] == 4.2992
    assert overview["review_date_min"] == date(2008, 8, 28)
    assert overview["review_date_max"] == date(2023, 3, 21)
    assert overview["reviewed_product_count"] == 2351
    assert overview["unreviewed_product_count"] == 6143

    brands = data["brands"]
    assert brands["top_by_reviews"][0]["brand_name"] == "CLINIQUE"
    assert brands["top_by_reviews"][0]["review_count"] == 49029
    assert brands["top_by_reviews"][0]["product_count"] == 179
    assert brands["top_by_rating"][0]["brand_name"] == "DAMDAM"
    assert brands["top_by_rating"][0]["avg_rating"] == 4.7393
    assert all(
        item["review_count"] >= 1000
        for item in (
            brands["top_by_rating"]
            + brands["bottom_by_rating"]
        )
    )

    products = data["products"]
    assert products["top_by_reviews"][0]["product_id"] == "P420652"
    assert products["top_by_reviews"][0]["review_count"] == 16138
    assert products["top_by_rating"][0]["product_id"] == "P476676"
    assert products["top_by_rating"][0]["avg_rating"] == 4.9623
    assert all(
        item["review_count"] >= 50
        for item in (
            products["top_by_rating"]
            + products["bottom_by_rating"]
        )
    )

    trends = data["trends"]
    assert len(trends["items"]) == 16
    assert trends["partial_periods"] == ["2008", "2023"]
    assert sum(
        item["review_count"]
        for item in trends["items"]
    ) == 1094411

    categories = data["categories"]
    assert len(categories["product_mix"]) == 9
    assert sum(
        item["product_count"]
        for item in categories["product_mix"]
    ) == 8494
    assert sum(
        item["review_count"]
        for item in categories["product_mix"]
    ) == 1094411
    assert len(categories["review_distribution"]) == 13
    assert sum(
        item["review_count"]
        for item in categories["review_distribution"]
    ) == 1094411
    assert (
        categories["review_distribution"][0][
            "secondary_category"
        ]
        == "Moisturizers"
    )
    assert "Skincare" in categories["note"]

    # 品牌产品数量包含无评论产品，而不是只统计有评论产品。
    brand_ranking = d.get_brand_rankings(
        limit=50,
        min_reviews=1000,
    )
    dermalogica = next(
        item
        for item in brand_ranking["top_by_reviews"]
        if item["brand_name"] == "Dermalogica"
    )
    assert dermalogica["product_count"] == 51


def test_live_dashboard_month_trend_partial_periods():

    service = d.DashboardService(
        ttl_seconds=60,
        max_workers=6,
    )

    result = service.get_dashboard(
        trend_granularity="month",
    )
    trends = result["data"]["trends"]

    assert len(trends["items"]) == 176
    assert trends["partial_periods"] == [
        "2008-08",
        "2023-03",
    ]
    assert sum(
        item["review_count"]
        for item in trends["items"]
    ) == 1094411
