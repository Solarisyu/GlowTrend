from datetime import date
from decimal import Decimal

from app import graph_agent


def make_row(day, count, rating="4.0", rec=80, not_rec=20,
             response=100, rate="80.00", coverage="100.00"):
    return (
        date.fromisoformat(day),
        count,
        Decimal(rating) if rating is not None else None,
        rec,
        not_rec,
        response,
        Decimal(rate) if rate is not None else None,
        Decimal(coverage) if coverage is not None else None,
    )


def test_review_trend_summary_ranks_by_count(monkeypatch):
    rows = [
        make_row("2020-01-01", 100),
        make_row("2020-02-01", 300),
        make_row("2020-03-01", 200),
        make_row("2020-04-01", 300),
    ]
    monkeypatch.setattr(graph_agent, "get_review_trends", lambda granularity: rows)

    result = graph_agent.tool_get_review_trends("month")
    summary = result["summary"]

    assert summary["period_count"] == 4
    assert summary["total_review_count"] == 900
    assert summary["highest_review_period"]["period_start"] == date(2020, 2, 1)
    assert summary["lowest_review_period"]["review_count"] == 100
    assert [row["review_count"] for row in summary["top_10_periods"]] == [
        300, 300, 200, 100
    ]
    assert summary["top_10_periods"][0]["period_start"] == date(2020, 2, 1)
    assert summary["top_10_periods"][1]["period_start"] == date(2020, 4, 1)
    assert summary["partial_periods"] == ["2008-08", "2023-03"]


def test_review_trend_summary_ignores_null_recommendation_rates(monkeypatch):
    rows = [
        make_row(
            "2016-01-01", 50, rec=0, not_rec=0, response=0,
            rate=None, coverage="0.00"
        ),
        make_row(
            "2017-01-01", 100, rec=85, not_rec=15, response=100,
            rate="85.00", coverage="100.00"
        ),
        make_row(
            "2018-01-01", 120, rec=90, not_rec=30, response=120,
            rate="75.00", coverage="100.00"
        ),
    ]
    monkeypatch.setattr(graph_agent, "get_review_trends", lambda granularity: rows)

    result = graph_agent.tool_get_review_trends("year")
    summary = result["summary"]

    assert summary["highest_recommendation_rate_period"]["period_start"] == date(2017, 1, 1)
    assert summary["lowest_recommendation_rate_period"]["period_start"] == date(2018, 1, 1)
    assert summary["no_recommendation_data_periods"] == ["2016-01-01"]
    assert summary["partial_periods"] == ["2008", "2023"]


def test_review_trend_summary_handles_empty_result(monkeypatch):
    monkeypatch.setattr(graph_agent, "get_review_trends", lambda granularity: [])

    result = graph_agent.tool_get_review_trends("year")

    assert result["results"] == []
    assert result["summary"]["period_count"] == 0
    assert result["summary"]["total_review_count"] == 0
    assert result["summary"]["highest_review_period"] is None
    assert result["summary"]["lowest_review_period"] is None
    assert result["summary"]["top_10_periods"] == []
