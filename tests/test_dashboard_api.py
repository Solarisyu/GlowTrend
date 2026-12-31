
from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import main as api_main


class ExplodingChatService:
    """确保 Dashboard 请求不会调用聊天 Agent。"""

    def chat(self, *args, **kwargs):
        raise AssertionError("Dashboard 不应调用 ChatService")


class FakeDashboardService:

    def __init__(self, result=None, error=None):
        self.result = result or make_dashboard_result()
        self.error = error
        self.calls = []

    def get_dashboard(self, **kwargs):
        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error

        return self.result


def make_dashboard_result():
    return {
        "generated_at": datetime(
            2026,
            12,
            30,
            23,
            20,
            tzinfo=timezone.utc,
        ),
        "data": {
            "overview": {
                "brand_count": 304,
                "product_count": 8494,
                "review_count": 1094411,
                "average_rating": 4.2992,
                "review_date_min": date(2008, 8, 28),
                "review_date_max": date(2023, 3, 21),
                "reviewed_product_count": 2351,
                "unreviewed_product_count": 6143,
            },
            "brands": {
                "review_limit": 10,
                "rating_min_reviews": 1000,
                "top_by_reviews": [
                    {
                        "brand_id": 1254,
                        "brand_name": "CLINIQUE",
                        "product_count": 179,
                        "review_count": 49029,
                        "avg_rating": 4.2498,
                    }
                ],
                "top_by_rating": [
                    {
                        "brand_id": 6349,
                        "brand_name": "DAMDAM",
                        "product_count": 8,
                        "review_count": 1128,
                        "avg_rating": 4.7393,
                    }
                ],
                "bottom_by_rating": [
                    {
                        "brand_id": 6355,
                        "brand_name": "Topicals",
                        "product_count": 6,
                        "review_count": 1838,
                        "avg_rating": 3.6605,
                    }
                ],
            },
            "products": {
                "review_limit": 10,
                "rating_min_reviews": 50,
                "top_by_reviews": [
                    {
                        "product_id": "P420652",
                        "product_name": "Lip Sleeping Mask",
                        "brand_name": "LANEIGE",
                        "primary_category": "Skincare",
                        "price_usd": 24.0,
                        "review_count": 16138,
                        "avg_rating": 4.3505,
                    }
                ],
                "top_by_rating": [
                    {
                        "product_id": "P476676",
                        "product_name": "Youth Reformer",
                        "brand_name": "FaceGym",
                        "primary_category": "Skincare",
                        "price_usd": 110.0,
                        "review_count": 53,
                        "avg_rating": 4.9623,
                    }
                ],
                "bottom_by_rating": [
                    {
                        "product_id": "P460855",
                        "product_name": "Clean Lip Balm",
                        "brand_name": "SEPHORA COLLECTION",
                        "primary_category": "Skincare",
                        "price_usd": 7.0,
                        "review_count": 611,
                        "avg_rating": 2.2799,
                    }
                ],
            },
            "trends": {
                "granularity": "year",
                "partial_periods": ["2008", "2023"],
                "items": [
                    {
                        "period_start": date(2022, 1, 1),
                        "review_count": 192227,
                        "avg_rating": 4.3384,
                        "recommended_count": 164784,
                        "not_recommended_count": 27443,
                        "recommendation_response_count": 192227,
                        "recommendation_rate_pct": 85.72,
                        "recommendation_coverage_pct": 100.0,
                        "is_partial": False,
                    }
                ],
            },
            "categories": {
                "product_mix": [
                    {
                        "primary_category": "Skincare",
                        "product_count": 2420,
                        "review_count": 1094411,
                        "avg_rating": 4.2992,
                    }
                ],
                "review_distribution": [
                    {
                        "secondary_category": "Moisturizers",
                        "product_count": 551,
                        "reviewed_product_count": 538,
                        "review_count": 297399,
                        "avg_rating": 4.3173,
                    }
                ],
                "note": (
                    "当前数据中评论仅覆盖 Skincare 主品类；"
                    "评论分布使用 secondary_category 展示。"
                ),
            },
        },
    }


def make_client(fake_service=None):
    fake_service = fake_service or FakeDashboardService()
    app = api_main.create_app(
        chat_service=ExplodingChatService(),
        dashboard_service=fake_service,
    )
    return TestClient(app), fake_service


def test_dashboard_endpoint_returns_full_json():

    client, fake = make_client()

    response = client.get("/api/dashboard")

    assert response.status_code == 200

    body = response.json()

    assert body["success"] is True
    assert "generated_at" in body
    assert set(body["data"]) == {
        "overview",
        "brands",
        "products",
        "trends",
        "categories",
    }
    assert body["data"]["overview"] == {
        "brand_count": 304,
        "product_count": 8494,
        "review_count": 1094411,
        "average_rating": 4.2992,
        "review_date_min": "2008-08-28",
        "review_date_max": "2023-03-21",
        "reviewed_product_count": 2351,
        "unreviewed_product_count": 6143,
    }
    assert (
        body["data"]["brands"]["top_by_reviews"][0][
            "brand_name"
        ]
        == "CLINIQUE"
    )
    assert (
        body["data"]["trends"]["partial_periods"]
        == ["2008", "2023"]
    )
    assert (
        body["data"]["categories"]["review_distribution"][0][
            "secondary_category"
        ]
        == "Moisturizers"
    )

    assert fake.calls == [
        {
            "brand_limit": 10,
            "brand_min_reviews": 1000,
            "product_limit": 10,
            "product_min_reviews": 50,
            "trend_granularity": "year",
            "category_limit": 10,
        }
    ]


def test_dashboard_endpoint_accepts_parameters():

    client, fake = make_client()

    response = client.get(
        "/api/dashboard",
        params={
            "brand_limit": 5,
            "brand_min_reviews": 500,
            "product_limit": 8,
            "product_min_reviews": 20,
            "trend_granularity": "month",
            "category_limit": 6,
        },
    )

    assert response.status_code == 200
    assert fake.calls == [
        {
            "brand_limit": 5,
            "brand_min_reviews": 500,
            "product_limit": 8,
            "product_min_reviews": 20,
            "trend_granularity": "month",
            "category_limit": 6,
        }
    ]


@pytest.mark.parametrize(
    "params",
    [
        {"brand_limit": 0},
        {"brand_limit": 51},
        {"brand_min_reviews": 0},
        {"product_limit": 0},
        {"product_limit": 51},
        {"product_min_reviews": 0},
        {"trend_granularity": "week"},
        {"category_limit": 0},
        {"category_limit": 51},
    ],
)
def test_dashboard_endpoint_rejects_invalid_parameters(
    params,
):

    client, fake = make_client()

    response = client.get(
        "/api/dashboard",
        params=params,
    )

    assert response.status_code == 422
    assert fake.calls == []


def test_dashboard_endpoint_ignores_sql_and_schema_params():

    client, fake = make_client()

    response = client.get(
        "/api/dashboard",
        params={
            "sql": "DROP TABLE reviews",
            "schema": "pg_catalog",
        },
    )

    assert response.status_code == 200
    assert "sql" not in fake.calls[0]
    assert "schema" not in fake.calls[0]
    assert fake.calls[0]["brand_limit"] == 10


def test_dashboard_endpoint_returns_generic_500():

    fake = FakeDashboardService(
        error=RuntimeError(
            "secret api_key=test-secret-password"
        )
    )
    client, _ = make_client(fake)

    response = client.get("/api/dashboard")

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Dashboard 数据加载失败，请稍后重试。",
    }
    assert "secret" not in response.text
    assert "Traceback" not in response.text
    assert "test-secret-password" not in response.text


def test_dashboard_does_not_invoke_chat_agent():

    client, _ = make_client()

    response = client.get("/api/dashboard")

    assert response.status_code == 200


def test_existing_routes_and_dashboard_openapi_are_present():

    client, _ = make_client()

    assert client.get("/health").status_code == 200

    openapi = client.get("/openapi.json").json()

    assert "/health" in openapi["paths"]
    assert "/api/chat" in openapi["paths"]
    assert "/api/dashboard" in openapi["paths"]
