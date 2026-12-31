
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.tools import dashboard_tools as d


# ==========================================
# 1. 查询映射与 SQL 口径
# ==========================================

def test_get_overview_maps_real_columns(monkeypatch):

    row = (
        304,
        8494,
        1094411,
        Decimal("4.2992"),
        date(2008, 8, 28),
        date(2023, 3, 21),
        2351,
    )

    captured = {}

    def fake_query(sql, params=None):
        captured["sql"] = sql
        return [row]

    monkeypatch.setattr(
        d,
        "execute_read_query",
        fake_query,
    )

    result = d.get_overview()

    assert result == {
        "brand_count": 304,
        "product_count": 8494,
        "review_count": 1094411,
        "average_rating": 4.2992,
        "review_date_min": date(2008, 8, 28),
        "review_date_max": date(2023, 3, 21),
        "reviewed_product_count": 2351,
        "unreviewed_product_count": 6143,
    }
    assert "product_review_stats" in captured["sql"]


def test_brand_rankings_mapping_and_parameters(monkeypatch):

    rows = [
        (
            "reviews",
            1,
            1254,
            "CLINIQUE",
            179,
            49029,
            Decimal("4.2498"),
        ),
        (
            "rating_top",
            1,
            6349,
            "DAMDAM",
            8,
            1128,
            Decimal("4.7393"),
        ),
        (
            "rating_bottom",
            1,
            6355,
            "Topicals",
            6,
            1838,
            Decimal("3.6605"),
        ),
    ]

    captured = {}

    def fake_query(sql, params=None):
        captured["sql"] = sql
        captured["params"] = params
        return rows

    monkeypatch.setattr(
        d,
        "execute_read_query",
        fake_query,
    )

    result = d.get_brand_rankings(
        limit=5,
        min_reviews=100,
    )

    assert result["top_by_reviews"][0] == {
        "brand_id": 1254,
        "brand_name": "CLINIQUE",
        "product_count": 179,
        "review_count": 49029,
        "avg_rating": 4.2498,
    }
    assert result["top_by_rating"][0]["brand_name"] == "DAMDAM"
    assert (
        result["bottom_by_rating"][0]["brand_name"]
        == "Topicals"
    )

    sql = captured["sql"]

    assert "product_review_stats" in sql
    assert "COUNT(DISTINCT p.product_id)" in sql
    assert "LEFT JOIN products" in sql
    assert "LEFT JOIN product_review_stats" in sql
    assert "actual_average_rating" in sql
    assert "actual_review_count" in sql
    assert "review_count >= %s" in sql
    assert captured["params"] == (5, 100, 5, 100, 5)


def test_product_rankings_mapping_and_parameters(monkeypatch):

    rows = [
        (
            "reviews",
            1,
            "P420652",
            "Lip Sleeping Mask",
            "LANEIGE",
            "Skincare",
            Decimal("24.00"),
            16138,
            Decimal("4.3505"),
        ),
        (
            "rating_top",
            1,
            "P476676",
            "Youth Reformer",
            "FaceGym",
            "Skincare",
            Decimal("110.00"),
            53,
            Decimal("4.9623"),
        ),
        (
            "rating_bottom",
            1,
            "P460855",
            "Clean Lip Balm",
            "SEPHORA COLLECTION",
            "Skincare",
            Decimal("7.00"),
            611,
            Decimal("2.2799"),
        ),
    ]

    captured = {}

    def fake_query(sql, params=None):
        captured["sql"] = sql
        captured["params"] = params
        return rows

    monkeypatch.setattr(
        d,
        "execute_read_query",
        fake_query,
    )

    result = d.get_product_rankings(
        limit=4,
        min_reviews=30,
    )

    assert result["top_by_reviews"][0] == {
        "product_id": "P420652",
        "product_name": "Lip Sleeping Mask",
        "brand_name": "LANEIGE",
        "primary_category": "Skincare",
        "price_usd": 24.0,
        "review_count": 16138,
        "avg_rating": 4.3505,
    }
    assert result["top_by_rating"][0]["price_usd"] == 110.0
    assert result["bottom_by_rating"][0]["avg_rating"] == 2.2799
    assert captured["params"] == (4, 30, 4, 30, 4)
    assert "LEFT JOIN product_review_stats" in captured["sql"]
    assert "review_count >= %s" in captured["sql"]


def test_category_queries_use_source_fields(monkeypatch):

    calls = []
    primary_rows = [
        ("Skincare", 2420, 1094411, Decimal("4.2992")),
        ("Makeup", 2369, 0, None),
    ]
    secondary_rows = [
        ("Moisturizers", 551, 538, 297399, Decimal("4.3173")),
    ]

    def fake_query(sql, params=None):
        calls.append((sql, params))

        if "primary_category" in sql:
            return primary_rows
        return secondary_rows

    monkeypatch.setattr(
        d,
        "execute_read_query",
        fake_query,
    )

    product_mix = d.get_primary_category_mix()
    review_distribution = (
        d.get_secondary_category_distribution(7)
    )

    assert product_mix[0]["primary_category"] == "Skincare"
    assert product_mix[0]["avg_rating"] == 4.2992
    assert product_mix[1]["avg_rating"] is None
    assert review_distribution[0] == {
        "secondary_category": "Moisturizers",
        "product_count": 551,
        "reviewed_product_count": 538,
        "review_count": 297399,
        "avg_rating": 4.3173,
    }
    assert calls[1][1] == (7,)
    assert "HAVING" in calls[1][0]
    assert "secondary_category IS NOT NULL" in calls[1][0]


def test_dashboard_trends_marks_partial_year_periods(monkeypatch):

    rows = [
        (
            date(2008, 1, 1),
            2761,
            Decimal("4.4531"),
            0,
            0,
            0,
            None,
            Decimal("0.0"),
        ),
        (
            date(2010, 1, 1),
            1000,
            Decimal("4.2"),
            800,
            200,
            1000,
            Decimal("80.0"),
            Decimal("100.0"),
        ),
        (
            date(2023, 1, 1),
            49531,
            Decimal("4.2898"),
            41559,
            7930,
            49489,
            Decimal("83.98"),
            Decimal("99.92"),
        ),
    ]

    monkeypatch.setattr(
        d,
        "get_review_trends",
        lambda granularity: rows,
    )
    monkeypatch.setattr(
        d,
        "get_review_date_range",
        lambda: (
            date(2008, 8, 28),
            date(2023, 3, 21),
        ),
    )

    result = d.get_dashboard_trends("year")

    assert result["partial_periods"] == ["2008", "2023"]
    assert [item["is_partial"] for item in result["items"]] == [
        True,
        False,
        True,
    ]
    assert result["items"][1]["recommendation_rate_pct"] == 80.0
    assert result["items"][1]["recommendation_coverage_pct"] == 100.0


def test_dashboard_trends_marks_partial_month_periods(monkeypatch):

    rows = [
        (
            date(2008, 8, 1),
            28,
            Decimal("4.25"),
            0,
            0,
            0,
            None,
            Decimal("0.0"),
        ),
        (
            date(2010, 1, 1),
            1000,
            Decimal("4.2"),
            800,
            200,
            1000,
            Decimal("80.0"),
            Decimal("100.0"),
        ),
        (
            date(2023, 3, 1),
            15870,
            Decimal("4.3098"),
            13434,
            2436,
            15870,
            Decimal("84.65"),
            Decimal("100.0"),
        ),
    ]

    monkeypatch.setattr(
        d,
        "get_review_trends",
        lambda granularity: rows,
    )
    monkeypatch.setattr(
        d,
        "get_review_date_range",
        lambda: (
            date(2008, 8, 28),
            date(2023, 3, 21),
        ),
    )

    result = d.get_dashboard_trends("month")

    assert result["partial_periods"] == [
        "2008-08",
        "2023-03",
    ]
    assert result["items"][0]["is_partial"] is True
    assert result["items"][1]["is_partial"] is False
    assert result["items"][2]["is_partial"] is True


def test_full_calendar_period_is_not_marked_partial():

    assert d._is_partial_period(
        date(2010, 1, 1),
        "year",
        date(2010, 1, 1),
        date(2010, 12, 31),
    ) is False
    assert d._is_partial_period(
        date(2010, 1, 1),
        "month",
        date(2010, 1, 1),
        date(2010, 1, 31),
    ) is False


# ==========================================
# 2. 参数校验
# ==========================================

@pytest.mark.parametrize(
    "kwargs",
    [
        {"brand_limit": 0},
        {"brand_limit": 51},
        {"brand_limit": 1.5},
        {"brand_limit": True},
        {"brand_min_reviews": 0},
        {"brand_min_reviews": "100"},
        {"product_limit": 51},
        {"product_min_reviews": -1},
        {"trend_granularity": "week"},
        {"category_limit": 0},
        {"category_limit": 51},
    ],
)
def test_dashboard_service_rejects_invalid_parameters(
    monkeypatch,
    kwargs,
):

    def should_not_run(*args, **value):
        raise AssertionError("参数非法时不应执行查询")

    monkeypatch.setattr(
        d,
        "get_overview",
        should_not_run,
    )

    service = d.DashboardService(
        ttl_seconds=1,
        max_workers=1,
    )

    with pytest.raises(ValueError):
        service.get_dashboard(**kwargs)


def test_query_functions_reject_invalid_arguments(monkeypatch):

    monkeypatch.setattr(
        d,
        "execute_read_query",
        lambda *args, **kwargs: (
            (_ for _ in ()).throw(
                AssertionError("不应执行查询")
            )
        ),
    )

    with pytest.raises(ValueError):
        d.get_brand_rankings(limit=0)

    with pytest.raises(ValueError):
        d.get_brand_rankings(min_reviews=0)

    with pytest.raises(ValueError):
        d.get_product_rankings(limit=51)

    with pytest.raises(ValueError):
        d.get_secondary_category_distribution(limit=0)

    with pytest.raises(ValueError):
        d.get_dashboard_trends("week")


# ==========================================
# 3. 缓存与线程安全
# ==========================================

def _fake_service_queries(monkeypatch):

    calls = {
        "overview": 0,
        "brands": 0,
        "products": 0,
        "trends": 0,
        "primary": 0,
        "secondary": 0,
    }

    def overview():
        calls["overview"] += 1
        return {
            "brand_count": 304,
            "product_count": 8494,
            "review_count": 1094411,
            "average_rating": 4.2992,
            "review_date_min": date(2008, 8, 28),
            "review_date_max": date(2023, 3, 21),
            "reviewed_product_count": 2351,
            "unreviewed_product_count": 6143,
        }

    def brands(limit, min_reviews):
        calls["brands"] += 1
        return {
            "review_limit": limit,
            "rating_min_reviews": min_reviews,
            "top_by_reviews": [],
            "top_by_rating": [],
            "bottom_by_rating": [],
        }

    def products(limit, min_reviews):
        calls["products"] += 1
        return {
            "review_limit": limit,
            "rating_min_reviews": min_reviews,
            "top_by_reviews": [],
            "top_by_rating": [],
            "bottom_by_rating": [],
        }

    def review_trends(granularity):
        calls["trends"] += 1
        return [
            (
                date(2008, 1, 1),
                100,
                Decimal("4.2"),
                80,
                20,
                100,
                Decimal("80.0"),
                Decimal("100.0"),
            )
        ]

    def primary():
        calls["primary"] += 1
        return [
            {
                "primary_category": "Skincare",
                "product_count": 2420,
                "review_count": 1094411,
                "avg_rating": 4.2992,
            },
            {
                "primary_category": "Makeup",
                "product_count": 2369,
                "review_count": 0,
                "avg_rating": None,
            },
        ]

    def secondary(limit):
        calls["secondary"] += 1
        return []

    monkeypatch.setattr(d, "get_overview", overview)
    monkeypatch.setattr(d, "get_brand_rankings", brands)
    monkeypatch.setattr(d, "get_product_rankings", products)
    monkeypatch.setattr(
        d,
        "get_review_trends",
        review_trends,
    )
    monkeypatch.setattr(
        d,
        "get_primary_category_mix",
        primary,
    )
    monkeypatch.setattr(
        d,
        "get_secondary_category_distribution",
        secondary,
    )

    return calls


def test_dashboard_service_caches_complete_response(
    monkeypatch,
):

    calls = _fake_service_queries(monkeypatch)
    service = d.DashboardService(
        ttl_seconds=60,
        max_workers=4,
    )

    first = service.get_dashboard()
    second = service.get_dashboard()

    assert first == second
    assert first["data"]["overview"]["brand_count"] == 304
    assert first["data"]["trends"]["partial_periods"] == [
        "2008"
    ]
    assert (
        "Skincare"
        in first["data"]["categories"]["note"]
    )
    assert all(count == 1 for count in calls.values())

    service.get_dashboard(trend_granularity="month")

    assert all(count == 2 for count in calls.values())


def test_dashboard_service_cache_expires(monkeypatch):

    calls = _fake_service_queries(monkeypatch)
    service = d.DashboardService(
        ttl_seconds=0.05,
        max_workers=2,
    )

    service.get_dashboard()
    service.get_dashboard()
    assert calls["overview"] == 1

    time.sleep(0.08)
    service.get_dashboard()

    assert calls["overview"] == 2


def test_ttl_cache_loads_same_key_once_concurrently():

    cache = d.TTLCache(ttl_seconds=60)
    calls = {"count": 0}
    lock = threading.Lock()

    def loader():
        with lock:
            calls["count"] += 1
        time.sleep(0.05)
        return {"value": 1}

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(
            executor.map(
                lambda _: cache.get_or_load("key", loader),
                range(5),
            )
        )

    assert calls["count"] == 1
    assert results == [{"value": 1}] * 5


def test_ttl_cache_returns_deep_copy():

    cache = d.TTLCache(ttl_seconds=60)
    calls = {"count": 0}

    def loader():
        calls["count"] += 1
        return {"value": 1}

    first = cache.get_or_load("key", loader)
    first["value"] = 99
    second = cache.get_or_load("key", loader)

    assert second == {"value": 1}
    assert calls["count"] == 1


def test_dashboard_service_does_not_use_llm(monkeypatch):

    import app.llm

    monkeypatch.setattr(
        app.llm,
        "get_client",
        lambda: (_ for _ in ()).throw(
            AssertionError("Dashboard 不应调用 LLM")
        ),
    )
    _fake_service_queries(monkeypatch)

    service = d.DashboardService(
        ttl_seconds=60,
        max_workers=2,
    )
    result = service.get_dashboard()

    assert result["data"]["overview"]["brand_count"] == 304
    assert isinstance(result["generated_at"], datetime)
    assert result["generated_at"].tzinfo == timezone.utc
