"""GlowTrend FastAPI 后端入口。

本模块只负责把现有 LangGraph Agent 封装为 HTTP API，
不改变 Agent 内部的工具注册、SQL 校验和业务口径。

当前为本地开发 MVP：所有会话历史都保存在进程内 MemorySaver 中，
尚未实现身份认证、生产级多用户隔离或持久化。
"""

import json
import logging
import threading
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.graph_agent import SYSTEM_PROMPT, build_graph
from app.tools.dashboard_tools import (
    DEFAULT_BRAND_LIMIT,
    DEFAULT_BRAND_MIN_REVIEWS,
    DEFAULT_CATEGORY_LIMIT,
    DEFAULT_PRODUCT_LIMIT,
    DEFAULT_PRODUCT_MIN_REVIEWS,
    DEFAULT_TREND_GRANULARITY,
    MAX_DASHBOARD_LIMIT,
    MAX_MIN_REVIEWS,
    DashboardService,
)


logger = logging.getLogger("glowtrend.api")

MAX_MESSAGE_LENGTH = 4000
MAX_CONVERSATION_ID_LENGTH = 100
AGENT_RECURSION_LIMIT = 20

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


# ==========================================
# 1. Pydantic 请求 / 响应模型
# ==========================================

class ChatRequest(BaseModel):
    """聊天请求。

    只允许 message 和 conversation_id，禁止客户端传入 SQL 或 schema。
    """

    model_config = ConfigDict(extra="forbid")

    message: str = Field(
        ...,
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
        description="用户自然语言消息。",
    )
    conversation_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=MAX_CONVERSATION_ID_LENGTH,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="可选会话 ID；不传时由服务端生成 UUID。",
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("message 不能为空")
        return value


class QueryRecord(BaseModel):
    """从动态查询工具结果中提取的结构化查询记录。"""

    sql: str
    columns: list[str] = Field(default_factory=list)
    row_count: int = 0
    rows: list[dict[str, Any]] = Field(default_factory=list)
    truncated: bool = False
    row_limit: int | None = None
    validation: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    success: bool = True
    conversation_id: str
    answer: str
    query_records: list[QueryRecord] = Field(
        default_factory=list
    )


class HealthResponse(BaseModel):
    status: str
    service: str


class DashboardOverview(BaseModel):
    brand_count: int
    product_count: int
    review_count: int
    average_rating: float | None
    review_date_min: date | None
    review_date_max: date | None
    reviewed_product_count: int
    unreviewed_product_count: int


class BrandRankingItem(BaseModel):
    brand_id: int
    brand_name: str
    product_count: int
    review_count: int
    avg_rating: float | None


class ProductRankingItem(BaseModel):
    product_id: str
    product_name: str
    brand_name: str | None
    primary_category: str
    price_usd: float | None
    review_count: int
    avg_rating: float | None


class DashboardBrands(BaseModel):
    review_limit: int
    rating_min_reviews: int
    top_by_reviews: list[BrandRankingItem] = Field(
        default_factory=list
    )
    top_by_rating: list[BrandRankingItem] = Field(
        default_factory=list
    )
    bottom_by_rating: list[BrandRankingItem] = Field(
        default_factory=list
    )


class DashboardProducts(BaseModel):
    review_limit: int
    rating_min_reviews: int
    top_by_reviews: list[ProductRankingItem] = Field(
        default_factory=list
    )
    top_by_rating: list[ProductRankingItem] = Field(
        default_factory=list
    )
    bottom_by_rating: list[ProductRankingItem] = Field(
        default_factory=list
    )


class DashboardTrendItem(BaseModel):
    period_start: date
    review_count: int
    avg_rating: float | None
    recommended_count: int
    not_recommended_count: int
    recommendation_response_count: int
    recommendation_rate_pct: float | None
    recommendation_coverage_pct: float | None
    is_partial: bool


class DashboardTrends(BaseModel):
    granularity: Literal["year", "month"]
    partial_periods: list[str] = Field(
        default_factory=list
    )
    items: list[DashboardTrendItem] = Field(
        default_factory=list
    )


class PrimaryCategoryItem(BaseModel):
    primary_category: str
    product_count: int
    review_count: int
    avg_rating: float | None


class SecondaryCategoryItem(BaseModel):
    secondary_category: str
    product_count: int
    reviewed_product_count: int
    review_count: int
    avg_rating: float | None


class DashboardCategories(BaseModel):
    product_mix: list[PrimaryCategoryItem] = Field(
        default_factory=list
    )
    review_distribution: list[SecondaryCategoryItem] = (
        Field(default_factory=list)
    )
    note: str


class DashboardData(BaseModel):
    overview: DashboardOverview
    brands: DashboardBrands
    products: DashboardProducts
    trends: DashboardTrends
    categories: DashboardCategories


class DashboardResponse(BaseModel):
    success: bool = True
    generated_at: datetime
    data: DashboardData


# ==========================================
# 2. 会话服务：复用现有 LangGraph Agent + MemorySaver
# ==========================================

@dataclass
class ChatResult:
    conversation_id: str
    answer: str
    query_records: list[QueryRecord] = field(
        default_factory=list
    )


class ChatService:
    """封装单次聊天调用和会话初始化。

    LangGraph 的 MemorySaver 以 thread_id 隔离状态。
    同一 conversation_id 首次调用时注入 SYSTEM_PROMPT，
    后续调用只追加新的用户消息，依赖 checkpointer 恢复历史。
    """

    def __init__(self, graph):
        self.graph = graph
        self._locks = {}
        self._locks_guard = threading.Lock()

    def _get_conversation_lock(self, conversation_id):
        with self._locks_guard:
            lock = self._locks.get(conversation_id)
            if lock is None:
                lock = threading.Lock()
                self._locks[conversation_id] = lock
            return lock

    def _get_previous_messages(self, config):
        snapshot = self.graph.get_state(config)

        if isinstance(snapshot, dict):
            values = snapshot.get("values") or {}
        else:
            values = getattr(snapshot, "values", None) or {}

        if not isinstance(values, dict):
            return []

        messages = values.get("messages") or []

        if not isinstance(messages, list):
            return []

        return list(messages)

    def chat(
        self,
        message,
        conversation_id=None,
    ):
        conversation_id = (
            conversation_id or str(uuid.uuid4())
        )

        lock = self._get_conversation_lock(
            conversation_id
        )

        with lock:

            config = {
                "configurable": {
                    "thread_id": conversation_id,
                },
                "recursion_limit": AGENT_RECURSION_LIMIT,
            }

            previous_messages = self._get_previous_messages(
                config
            )

            new_messages_input = []

            # 只有 checkpointer 中还没有该会话消息时才添加系统提示词。
            if not previous_messages:
                new_messages_input.append({
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                })

            new_messages_input.append({
                "role": "user",
                "content": message,
            })

            result = self.graph.invoke(
                {"messages": new_messages_input},
                config=config,
            )

            if not isinstance(result, dict):
                raise RuntimeError(
                    "Agent 返回了无效的状态对象"
                )

            all_messages = result.get("messages")

            if not isinstance(all_messages, list):
                raise RuntimeError(
                    "Agent 返回了无效的消息列表"
                )

            if len(all_messages) >= len(previous_messages):
                current_messages = all_messages[
                    len(previous_messages):
                ]
            else:
                current_messages = all_messages

            answer = extract_agent_answer(
                current_messages
            )

            if not answer:
                raise RuntimeError(
                    "Agent 没有返回有效回答"
                )

            query_records = extract_query_records(
                current_messages
            )

            return ChatResult(
                conversation_id=conversation_id,
                answer=answer,
                query_records=query_records,
            )


# ==========================================
# 3. 消息解析
# ==========================================

def _get_message_value(message, key, default=None):
    if isinstance(message, dict):
        return message.get(key, default)
    return getattr(message, key, default)


def _content_to_text(content):
    """把字符串或多段内容转换为可返回的文本。"""

    if isinstance(content, str):
        return content.strip() or None

    if isinstance(content, list):

        parts = []

        for item in content:

            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if (
                    item.get("type")
                    in ("text", "output_text")
                    and isinstance(item.get("text"), str)
                ):
                    parts.append(item["text"])

        text = "\n".join(parts).strip()
        return text or None

    return None


def extract_agent_answer(messages):
    """提取本轮最后一条有效的 assistant 文本回答。"""

    for message in reversed(messages or []):

        role = _get_message_value(message, "role")

        if role != "assistant":
            continue

        if _get_message_value(message, "tool_calls"):
            continue

        answer = _content_to_text(
            _get_message_value(message, "content")
        )

        if answer:
            return answer

    return None


def extract_query_records(messages):
    """
    从本轮工具消息中可靠提取动态查询记录。

    只识别 query_database_natural_language 的成功结果，
    不执行任何 SQL，也不修改 Agent 工具逻辑。
    """

    tool_names = {}
    records = []

    for message in messages or []:

        role = _get_message_value(message, "role")

        if role == "assistant":

            for tool_call in (
                _get_message_value(message, "tool_calls")
                or []
            ):
                call_id = _get_message_value(
                    tool_call,
                    "id",
                )
                function_info = _get_message_value(
                    tool_call,
                    "function",
                )
                function_name = _get_message_value(
                    function_info,
                    "name",
                )

                if call_id and function_name:
                    tool_names[call_id] = function_name

            continue

        if role != "tool":
            continue

        call_id = _get_message_value(
            message,
            "tool_call_id",
        )

        if (
            tool_names.get(call_id)
            != "query_database_natural_language"
        ):
            continue

        content = _get_message_value(
            message,
            "content",
        )

        if isinstance(content, str):
            try:
                payload = json.loads(content)
            except (TypeError, ValueError):
                continue
        elif isinstance(content, dict):
            payload = content
        else:
            continue

        if (
            not isinstance(payload, dict)
            or not isinstance(payload.get("sql"), str)
        ):
            continue

        columns = payload.get("columns")
        if not isinstance(columns, list):
            columns = []
        columns = [str(column) for column in columns]

        rows = payload.get("rows")
        if not isinstance(rows, list):
            rows = []
        rows = [
            row for row in rows
            if isinstance(row, dict)
        ]

        row_count = payload.get("row_count")
        if type(row_count) is not int:
            row_count = len(rows)

        row_limit = payload.get("row_limit")
        if type(row_limit) is not int:
            row_limit = None

        validation = payload.get("validation")
        if not isinstance(validation, dict):
            validation = {}

        records.append(QueryRecord(
            sql=payload["sql"],
            columns=columns,
            row_count=row_count,
            rows=rows,
            truncated=bool(
                payload.get("truncated", False)
            ),
            row_limit=row_limit,
            validation=validation,
        ))

    return records


# ==========================================
# 4. FastAPI 应用
# ==========================================

def create_app(
    graph=None,
    chat_service=None,
    dashboard_service=None,
):
    """创建 FastAPI 应用。可注入 graph/service 便于测试。"""

    if chat_service is None:
        chat_service = ChatService(
            graph if graph is not None else build_graph()
        )

    if dashboard_service is None:
        dashboard_service = DashboardService()

    api = FastAPI(
        title="GlowTrend API",
        version="0.1.0",
        description=(
            "GlowTrend 本地开发 API。"
            "当前使用进程内 MemorySaver，未实现身份认证"
            "和生产级多用户隔离。"
        ),
    )

    api.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api.state.chat_service = chat_service
    api.state.dashboard_service = dashboard_service

    @api.get(
        "/health",
        response_model=HealthResponse,
        tags=["system"],
    )
    def health():
        return HealthResponse(
            status="ok",
            service="GlowTrend API",
        )

    @api.post(
        "/api/chat",
        response_model=ChatResponse,
        tags=["chat"],
    )
    def chat(request: ChatRequest):
        try:
            result = chat_service.chat(
                message=request.message,
                conversation_id=request.conversation_id,
            )
        except Exception:
            logger.exception(
                "Agent chat request failed"
            )
            raise HTTPException(
                status_code=500,
                detail="Agent 调用失败，请稍后重试。",
            )

        return ChatResponse(
            success=True,
            conversation_id=result.conversation_id,
            answer=result.answer,
            query_records=result.query_records,
        )

    @api.get(
        "/api/dashboard",
        response_model=DashboardResponse,
        tags=["dashboard"],
    )
    def dashboard(
        brand_limit: int = Query(
            DEFAULT_BRAND_LIMIT,
            ge=1,
            le=MAX_DASHBOARD_LIMIT,
        ),
        brand_min_reviews: int = Query(
            DEFAULT_BRAND_MIN_REVIEWS,
            ge=1,
            le=MAX_MIN_REVIEWS,
        ),
        product_limit: int = Query(
            DEFAULT_PRODUCT_LIMIT,
            ge=1,
            le=MAX_DASHBOARD_LIMIT,
        ),
        product_min_reviews: int = Query(
            DEFAULT_PRODUCT_MIN_REVIEWS,
            ge=1,
            le=MAX_MIN_REVIEWS,
        ),
        trend_granularity: Literal["year", "month"] = Query(
            DEFAULT_TREND_GRANULARITY,
        ),
        category_limit: int = Query(
            DEFAULT_CATEGORY_LIMIT,
            ge=1,
            le=MAX_DASHBOARD_LIMIT,
        ),
    ):
        try:
            result = dashboard_service.get_dashboard(
                brand_limit=brand_limit,
                brand_min_reviews=brand_min_reviews,
                product_limit=product_limit,
                product_min_reviews=product_min_reviews,
                trend_granularity=trend_granularity,
                category_limit=category_limit,
            )
        except Exception:
            logger.exception(
                "Dashboard request failed"
            )
            raise HTTPException(
                status_code=500,
                detail=(
                    "Dashboard 数据加载失败，"
                    "请稍后重试。"
                ),
            )

        return DashboardResponse.model_validate(result)

    @api.exception_handler(Exception)
    async def unhandled_exception_handler(
        request,
        exc,
    ):
        logger.exception(
            "Unhandled API error"
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "服务器内部错误，请稍后重试。",
            },
        )

    return api


app = create_app()
