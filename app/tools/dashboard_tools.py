"""GlowTrend Dashboard 固定只读查询。

所有 Dashboard 指标都通过确定性只读 SQL 获取：
- 不调用 DeepSeek
- 不经过 LangGraph Agent
- 不进入 Text-to-SQL 流程

品牌、产品、品类聚合优先使用 product_review_stats 视图；
该视图已按产品聚合真实评论，避免 Dashboard 每次刷新都重复扫描
原始 reviews 表。所有查询复用 execute_read_query() 的只读事务和
30 秒 statement_timeout。
"""

import calendar
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date, datetime, timezone

from app.tools.sql_tools import (
    execute_read_query,
    get_review_trends,
)


# ==========================================
# 1. 默认参数与限制
# ==========================================

DEFAULT_BRAND_LIMIT = 10
DEFAULT_BRAND_MIN_REVIEWS = 1000
DEFAULT_PRODUCT_LIMIT = 10
DEFAULT_PRODUCT_MIN_REVIEWS = 50
DEFAULT_CATEGORY_LIMIT = 10
DEFAULT_TREND_GRANULARITY = "year"

MAX_DASHBOARD_LIMIT = 50
MAX_MIN_REVIEWS = 10_000_000
DASHBOARD_CACHE_TTL_SECONDS = 60
MAX_CACHE_ENTRIES = 128


# ==========================================
# 2. SQL 查询
# ==========================================

OVERVIEW_SQL = """
    SELECT
        (SELECT COUNT(*) FROM brands) AS brand_count,
        (SELECT COUNT(*) FROM products) AS product_count,
        (SELECT COUNT(*) FROM reviews) AS review_count,
        (
            SELECT ROUND(AVG(rating)::numeric, 4)
            FROM reviews
        ) AS average_rating,
        (
            SELECT MIN(submission_time)
            FROM reviews
        ) AS review_date_min,
        (
            SELECT MAX(submission_time)
            FROM reviews
        ) AS review_date_max,
        (
            SELECT COUNT(*)
            FROM product_review_stats
            WHERE actual_review_count > 0
        ) AS reviewed_product_count
"""


BRAND_RANKINGS_SQL = """
    WITH brand_stats AS MATERIALIZED (
        SELECT
            b.brand_id,
            b.brand_name,
            COUNT(DISTINCT p.product_id) AS product_count,
            COALESCE(
                SUM(prs.actual_review_count),
                0
            ) AS review_count,
            SUM(
                prs.actual_average_rating
                * prs.actual_review_count
            ) / NULLIF(
                SUM(prs.actual_review_count),
                0
            ) AS avg_rating
        FROM brands b
        LEFT JOIN products p
            ON p.brand_id = b.brand_id
        LEFT JOIN product_review_stats prs
            ON prs.product_id = p.product_id
        GROUP BY
            b.brand_id,
            b.brand_name
    ),

    top_reviews AS (
        SELECT
            'reviews' AS ranking_type,
            ROW_NUMBER() OVER (
                ORDER BY review_count DESC, brand_id
            ) AS rank,
            brand_id,
            brand_name,
            product_count,
            review_count,
            ROUND(avg_rating::numeric, 4) AS avg_rating
        FROM brand_stats
        ORDER BY review_count DESC, brand_id
        LIMIT %s
    ),

    top_rating AS (
        SELECT
            'rating_top' AS ranking_type,
            ROW_NUMBER() OVER (
                ORDER BY
                    avg_rating DESC,
                    review_count DESC,
                    brand_id
            ) AS rank,
            brand_id,
            brand_name,
            product_count,
            review_count,
            ROUND(avg_rating::numeric, 4) AS avg_rating
        FROM brand_stats
        WHERE review_count >= %s
        ORDER BY
            avg_rating DESC,
            review_count DESC,
            brand_id
        LIMIT %s
    ),

    bottom_rating AS (
        SELECT
            'rating_bottom' AS ranking_type,
            ROW_NUMBER() OVER (
                ORDER BY
                    avg_rating ASC,
                    review_count DESC,
                    brand_id
            ) AS rank,
            brand_id,
            brand_name,
            product_count,
            review_count,
            ROUND(avg_rating::numeric, 4) AS avg_rating
        FROM brand_stats
        WHERE review_count >= %s
        ORDER BY
            avg_rating ASC,
            review_count DESC,
            brand_id
        LIMIT %s
    )

    SELECT
        ranking_type,
        rank,
        brand_id,
        brand_name,
        product_count,
        review_count,
        avg_rating
    FROM (
        SELECT * FROM top_reviews
        UNION ALL
        SELECT * FROM top_rating
        UNION ALL
        SELECT * FROM bottom_rating
    ) AS ranked
    ORDER BY ranking_type, rank
"""


PRODUCT_RANKINGS_SQL = """
    WITH product_stats AS MATERIALIZED (
        SELECT
            p.product_id,
            p.product_name,
            b.brand_name,
            p.primary_category,
            p.price_usd,
            COALESCE(
                prs.actual_review_count,
                0
            ) AS review_count,
            prs.actual_average_rating AS avg_rating
        FROM products p
        LEFT JOIN brands b
            ON p.brand_id = b.brand_id
        LEFT JOIN product_review_stats prs
            ON prs.product_id = p.product_id
    ),

    top_reviews AS (
        SELECT
            'reviews' AS ranking_type,
            ROW_NUMBER() OVER (
                ORDER BY review_count DESC, product_id
            ) AS rank,
            product_id,
            product_name,
            brand_name,
            primary_category,
            price_usd,
            review_count,
            ROUND(avg_rating::numeric, 4) AS avg_rating
        FROM product_stats
        ORDER BY review_count DESC, product_id
        LIMIT %s
    ),

    top_rating AS (
        SELECT
            'rating_top' AS ranking_type,
            ROW_NUMBER() OVER (
                ORDER BY
                    avg_rating DESC NULLS LAST,
                    review_count DESC,
                    product_id
            ) AS rank,
            product_id,
            product_name,
            brand_name,
            primary_category,
            price_usd,
            review_count,
            ROUND(avg_rating::numeric, 4) AS avg_rating
        FROM product_stats
        WHERE review_count >= %s
        ORDER BY
            avg_rating DESC NULLS LAST,
            review_count DESC,
            product_id
        LIMIT %s
    ),

    bottom_rating AS (
        SELECT
            'rating_bottom' AS ranking_type,
            ROW_NUMBER() OVER (
                ORDER BY
                    avg_rating ASC NULLS LAST,
                    review_count DESC,
                    product_id
            ) AS rank,
            product_id,
            product_name,
            brand_name,
            primary_category,
            price_usd,
            review_count,
            ROUND(avg_rating::numeric, 4) AS avg_rating
        FROM product_stats
        WHERE review_count >= %s
        ORDER BY
            avg_rating ASC NULLS LAST,
            review_count DESC,
            product_id
        LIMIT %s
    )

    SELECT
        ranking_type,
        rank,
        product_id,
        product_name,
        brand_name,
        primary_category,
        price_usd,
        review_count,
        avg_rating
    FROM (
        SELECT * FROM top_reviews
        UNION ALL
        SELECT * FROM top_rating
        UNION ALL
        SELECT * FROM bottom_rating
    ) AS ranked
    ORDER BY ranking_type, rank
"""


PRIMARY_CATEGORY_SQL = """
    SELECT
        p.primary_category,
        COUNT(DISTINCT p.product_id) AS product_count,
        COALESCE(
            SUM(prs.actual_review_count),
            0
        ) AS review_count,
        ROUND(
            (
                SUM(
                    prs.actual_average_rating
                    * prs.actual_review_count
                ) / NULLIF(
                    SUM(prs.actual_review_count),
                    0
                )
            )::numeric,
            4
        ) AS avg_rating
    FROM products p
    LEFT JOIN product_review_stats prs
        ON prs.product_id = p.product_id
    GROUP BY p.primary_category
    ORDER BY product_count DESC, p.primary_category
"""


SECONDARY_CATEGORY_SQL = """
    SELECT
        p.secondary_category,
        COUNT(DISTINCT p.product_id) AS product_count,
        COUNT(DISTINCT p.product_id) FILTER (
            WHERE prs.actual_review_count > 0
        ) AS reviewed_product_count,
        COALESCE(
            SUM(prs.actual_review_count),
            0
        ) AS review_count,
        ROUND(
            (
                SUM(
                    prs.actual_average_rating
                    * prs.actual_review_count
                ) / NULLIF(
                    SUM(prs.actual_review_count),
                    0
                )
            )::numeric,
            4
        ) AS avg_rating
    FROM products p
    LEFT JOIN product_review_stats prs
        ON prs.product_id = p.product_id
    WHERE p.secondary_category IS NOT NULL
    GROUP BY p.secondary_category
    HAVING COALESCE(
        SUM(prs.actual_review_count),
        0
    ) > 0
    ORDER BY review_count DESC, p.secondary_category
    LIMIT %s
"""


REVIEW_DATE_RANGE_SQL = """
    SELECT
        MIN(submission_time) AS review_date_min,
        MAX(submission_time) AS review_date_max
    FROM reviews
"""


# ==========================================
# 3. 参数校验与类型转换
# ==========================================

def _to_float(value):
    return None if value is None else float(value)


def _to_int(value):
    return 0 if value is None else int(value)


def _validate_limit(value, name):
    if (
        type(value) is not int
        or not 1 <= value <= MAX_DASHBOARD_LIMIT
    ):
        raise ValueError(
            f"{name} 必须是 1 到 "
            f"{MAX_DASHBOARD_LIMIT} 之间的整数"
        )


def _validate_min_reviews(value, name):
    if (
        type(value) is not int
        or not 1 <= value <= MAX_MIN_REVIEWS
    ):
        raise ValueError(
            f"{name} 必须是 1 到 "
            f"{MAX_MIN_REVIEWS} 之间的整数"
        )


def _validate_granularity(granularity):
    if granularity not in ("year", "month"):
        raise ValueError(
            "trend_granularity 必须是 year 或 month"
        )


# ==========================================
# 4. 固定查询实现
# ==========================================

def get_overview():
    """返回品牌数、产品数、评论数、平均评分和评论日期范围。"""

    rows = execute_read_query(OVERVIEW_SQL)

    if not rows:
        raise RuntimeError("总览查询未返回结果")

    row = rows[0]

    product_count = _to_int(row[1])
    reviewed_product_count = _to_int(row[6])

    return {
        "brand_count": _to_int(row[0]),
        "product_count": product_count,
        "review_count": _to_int(row[2]),
        "average_rating": _to_float(row[3]),
        "review_date_min": row[4],
        "review_date_max": row[5],
        "reviewed_product_count": reviewed_product_count,
        "unreviewed_product_count": (
            product_count - reviewed_product_count
        ),
    }


def get_brand_rankings(
    limit=DEFAULT_BRAND_LIMIT,
    min_reviews=DEFAULT_BRAND_MIN_REVIEWS,
):
    """返回品牌评论量榜、评分最高榜和评分最低榜。"""

    _validate_limit(limit, "brand_limit")
    _validate_min_reviews(
        min_reviews,
        "brand_min_reviews",
    )

    rows = execute_read_query(
        BRAND_RANKINGS_SQL,
        (
            limit,
            min_reviews,
            limit,
            min_reviews,
            limit,
        ),
    )

    top_by_reviews = []
    top_by_rating = []
    bottom_by_rating = []

    for row in rows:

        (
            ranking_type,
            _rank,
            brand_id,
            brand_name,
            product_count,
            review_count,
            avg_rating,
        ) = row

        item = {
            "brand_id": int(brand_id),
            "brand_name": brand_name,
            "product_count": _to_int(product_count),
            "review_count": _to_int(review_count),
            "avg_rating": _to_float(avg_rating),
        }

        if ranking_type == "reviews":
            top_by_reviews.append(item)
        elif ranking_type == "rating_top":
            top_by_rating.append(item)
        elif ranking_type == "rating_bottom":
            bottom_by_rating.append(item)

    return {
        "review_limit": limit,
        "rating_min_reviews": min_reviews,
        "top_by_reviews": top_by_reviews,
        "top_by_rating": top_by_rating,
        "bottom_by_rating": bottom_by_rating,
    }


def get_product_rankings(
    limit=DEFAULT_PRODUCT_LIMIT,
    min_reviews=DEFAULT_PRODUCT_MIN_REVIEWS,
):
    """返回产品评论量榜、评分最高榜和评分最低榜。"""

    _validate_limit(limit, "product_limit")
    _validate_min_reviews(
        min_reviews,
        "product_min_reviews",
    )

    rows = execute_read_query(
        PRODUCT_RANKINGS_SQL,
        (
            limit,
            min_reviews,
            limit,
            min_reviews,
            limit,
        ),
    )

    top_by_reviews = []
    top_by_rating = []
    bottom_by_rating = []

    for row in rows:

        (
            ranking_type,
            _rank,
            product_id,
            product_name,
            brand_name,
            primary_category,
            price_usd,
            review_count,
            avg_rating,
        ) = row

        item = {
            "product_id": product_id,
            "product_name": product_name,
            "brand_name": brand_name,
            "primary_category": primary_category,
            "price_usd": _to_float(price_usd),
            "review_count": _to_int(review_count),
            "avg_rating": _to_float(avg_rating),
        }

        if ranking_type == "reviews":
            top_by_reviews.append(item)
        elif ranking_type == "rating_top":
            top_by_rating.append(item)
        elif ranking_type == "rating_bottom":
            bottom_by_rating.append(item)

    return {
        "review_limit": limit,
        "rating_min_reviews": min_reviews,
        "top_by_reviews": top_by_reviews,
        "top_by_rating": top_by_rating,
        "bottom_by_rating": bottom_by_rating,
    }


def get_primary_category_mix():
    """返回主品类产品数量、评论数量和加权平均评分。"""

    rows = execute_read_query(PRIMARY_CATEGORY_SQL)

    return [
        {
            "primary_category": row[0],
            "product_count": _to_int(row[1]),
            "review_count": _to_int(row[2]),
            "avg_rating": _to_float(row[3]),
        }
        for row in rows
    ]


def get_secondary_category_distribution(
    limit=DEFAULT_CATEGORY_LIMIT,
):
    """返回有评论的二级品类分布，按评论数量降序。"""

    _validate_limit(limit, "category_limit")

    rows = execute_read_query(
        SECONDARY_CATEGORY_SQL,
        (limit,),
    )

    return [
        {
            "secondary_category": row[0],
            "product_count": _to_int(row[1]),
            "reviewed_product_count": _to_int(row[2]),
            "review_count": _to_int(row[3]),
            "avg_rating": _to_float(row[4]),
        }
        for row in rows
    ]


def get_review_date_range():
    """返回真实评论的最早、最晚日期。"""

    rows = execute_read_query(REVIEW_DATE_RANGE_SQL)

    if not rows:
        return None, None

    return rows[0][0], rows[0][1]


def _is_partial_period(
    period_start,
    granularity,
    date_min,
    date_max,
):
    """判断趋势周期是否被评论数据边界截断。"""

    if date_min is None or date_max is None:
        return False

    if granularity == "year":
        period_begin = date(period_start.year, 1, 1)
        period_end = date(period_start.year, 12, 31)
    else:
        period_begin = date(
            period_start.year,
            period_start.month,
            1,
        )
        last_day = calendar.monthrange(
            period_start.year,
            period_start.month,
        )[1]
        period_end = date(
            period_start.year,
            period_start.month,
            last_day,
        )

    starts_mid_period = (
        period_begin <= date_min <= period_end
        and date_min > period_begin
    )
    ends_mid_period = (
        period_begin <= date_max <= period_end
        and date_max < period_end
    )

    return starts_mid_period or ends_mid_period


def _period_key(period_start, granularity):
    if granularity == "year":
        return f"{period_start.year:04d}"
    return f"{period_start.year:04d}-{period_start.month:02d}"


def _build_trends_payload(
    granularity,
    rows,
    date_min,
    date_max,
):
    items = []
    partial_periods = []

    for row in rows:

        (
            period_start,
            review_count,
            avg_rating,
            recommended_count,
            not_recommended_count,
            recommendation_response_count,
            recommendation_rate_pct,
            recommendation_coverage_pct,
        ) = row

        if isinstance(period_start, str):
            period_start = date.fromisoformat(
                period_start[:10]
            )

        is_partial = _is_partial_period(
            period_start,
            granularity,
            date_min,
            date_max,
        )

        if is_partial:
            partial_periods.append(
                _period_key(period_start, granularity)
            )

        items.append({
            "period_start": period_start,
            "review_count": _to_int(review_count),
            "avg_rating": _to_float(avg_rating),
            "recommended_count": _to_int(
                recommended_count
            ),
            "not_recommended_count": _to_int(
                not_recommended_count
            ),
            "recommendation_response_count": _to_int(
                recommendation_response_count
            ),
            "recommendation_rate_pct": _to_float(
                recommendation_rate_pct
            ),
            "recommendation_coverage_pct": _to_float(
                recommendation_coverage_pct
            ),
            "is_partial": is_partial,
        })

    return {
        "granularity": granularity,
        "partial_periods": partial_periods,
        "items": items,
    }


def get_dashboard_trends(
    granularity=DEFAULT_TREND_GRANULARITY,
):
    """复用 get_review_trends()，并标记不完整周期。"""

    _validate_granularity(granularity)

    rows = get_review_trends(granularity)
    date_min, date_max = get_review_date_range()

    return _build_trends_payload(
        granularity,
        rows,
        date_min,
        date_max,
    )


# ==========================================
# 5. 线程安全 TTL 缓存
# ==========================================

class TTLCache:
    """按 key 隔离的线程安全 TTL 缓存。

    同一 key 的并发加载通过 per-key lock 串行化，避免缓存击穿；
    不同 key 可以并发执行。缓存值返回深拷贝，避免调用方修改缓存。
    """

    def __init__(
        self,
        ttl_seconds=DASHBOARD_CACHE_TTL_SECONDS,
    ):
        if (
            not isinstance(ttl_seconds, (int, float))
            or isinstance(ttl_seconds, bool)
            or ttl_seconds <= 0
        ):
            raise ValueError(
                "ttl_seconds 必须是正数"
            )

        self._ttl_seconds = float(ttl_seconds)
        self._entries = {}
        self._key_locks = {}
        self._lock = threading.Lock()

    def _get_key_lock(self, key):
        with self._lock:
            lock = self._key_locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._key_locks[key] = lock
            return lock

    def _prune_locked(self, now):
        if len(self._entries) > MAX_CACHE_ENTRIES:
            self._entries = {
                key: entry
                for key, entry in self._entries.items()
                if entry[0] > now
            }

    def get_or_load(self, key, loader):
        now = time.monotonic()

        with self._lock:
            entry = self._entries.get(key)

            if entry is not None and entry[0] > now:
                return deepcopy(entry[1])

        key_lock = self._get_key_lock(key)

        with key_lock:

            now = time.monotonic()

            with self._lock:
                entry = self._entries.get(key)

                if entry is not None and entry[0] > now:
                    return deepcopy(entry[1])

            value = loader()

            with self._lock:
                now = time.monotonic()
                self._entries[key] = (
                    now + self._ttl_seconds,
                    value,
                )
                self._prune_locked(now)

            return deepcopy(value)

    def clear(self):
        with self._lock:
            self._entries.clear()


# ==========================================
# 6. Dashboard 聚合服务
# ==========================================

class DashboardService:
    """并发执行固定查询，并对完整响应使用 60 秒 TTL 缓存。"""

    def __init__(
        self,
        ttl_seconds=DASHBOARD_CACHE_TTL_SECONDS,
        max_workers=6,
    ):
        if (
            type(max_workers) is not int
            or max_workers < 1
        ):
            raise ValueError(
                "max_workers 必须是正整数"
            )

        self._cache = TTLCache(ttl_seconds)
        self._max_workers = max_workers

    def clear_cache(self):
        self._cache.clear()

    def get_dashboard(
        self,
        brand_limit=DEFAULT_BRAND_LIMIT,
        brand_min_reviews=DEFAULT_BRAND_MIN_REVIEWS,
        product_limit=DEFAULT_PRODUCT_LIMIT,
        product_min_reviews=DEFAULT_PRODUCT_MIN_REVIEWS,
        trend_granularity=DEFAULT_TREND_GRANULARITY,
        category_limit=DEFAULT_CATEGORY_LIMIT,
    ):
        _validate_limit(brand_limit, "brand_limit")
        _validate_min_reviews(
            brand_min_reviews,
            "brand_min_reviews",
        )
        _validate_limit(product_limit, "product_limit")
        _validate_min_reviews(
            product_min_reviews,
            "product_min_reviews",
        )
        _validate_granularity(trend_granularity)
        _validate_limit(
            category_limit,
            "category_limit",
        )

        key = (
            brand_limit,
            brand_min_reviews,
            product_limit,
            product_min_reviews,
            trend_granularity,
            category_limit,
        )

        return self._cache.get_or_load(
            key,
            lambda: self._load_dashboard(
                brand_limit=brand_limit,
                brand_min_reviews=brand_min_reviews,
                product_limit=product_limit,
                product_min_reviews=product_min_reviews,
                trend_granularity=trend_granularity,
                category_limit=category_limit,
            ),
        )

    def _load_dashboard(
        self,
        brand_limit,
        brand_min_reviews,
        product_limit,
        product_min_reviews,
        trend_granularity,
        category_limit,
    ):
        with ThreadPoolExecutor(
            max_workers=self._max_workers
        ) as executor:

            overview_future = executor.submit(
                get_overview
            )
            brands_future = executor.submit(
                get_brand_rankings,
                brand_limit,
                brand_min_reviews,
            )
            products_future = executor.submit(
                get_product_rankings,
                product_limit,
                product_min_reviews,
            )
            trends_future = executor.submit(
                get_review_trends,
                trend_granularity,
            )
            primary_future = executor.submit(
                get_primary_category_mix
            )
            secondary_future = executor.submit(
                get_secondary_category_distribution,
                category_limit,
            )

            overview = overview_future.result()
            brands = brands_future.result()
            products = products_future.result()
            trend_rows = trends_future.result()
            product_mix = primary_future.result()
            review_distribution = (
                secondary_future.result()
            )

        trends = _build_trends_payload(
            trend_granularity,
            trend_rows,
            overview["review_date_min"],
            overview["review_date_max"],
        )

        reviewed_primary_categories = [
            item
            for item in product_mix
            if item["review_count"] > 0
        ]

        if len(reviewed_primary_categories) == 1:
            category_note = (
                "当前数据中评论仅覆盖 "
                f"{reviewed_primary_categories[0]['primary_category']} "
                "主品类产品；评论分布使用 "
                "secondary_category 展示。"
            )
        else:
            category_note = (
                "主品类产品数量按 primary_category 汇总；"
                "评论分布按 secondary_category 展示。"
            )

        return {
            "generated_at": datetime.now(timezone.utc),
            "data": {
                "overview": overview,
                "brands": brands,
                "products": products,
                "trends": trends,
                "categories": {
                    "product_mix": product_mix,
                    "review_distribution": (
                        review_distribution
                    ),
                    "note": category_note,
                },
            },
        }
