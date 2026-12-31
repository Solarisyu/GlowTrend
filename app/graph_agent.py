
import json
import operator
import re
import uuid

from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.llm import get_client
from app.tools.schema_tools import get_database_schema
from app.tools.natural_language_query import (
    query_database_natural_language,
)

from app.tools.sql_tools import (
    get_table_counts,
    get_top_brands_by_reviews,
    get_top_products_by_reviews,
    get_brand_rating_extremes,
    get_review_trends,
)


# ==========================================
# 1. Agent 状态定义
# ==========================================

class AgentState(TypedDict):
    messages: Annotated[list[dict], operator.add]


# ==========================================
# 2. 注册数据库工具
# ==========================================

def define_tool(name, description, properties, required=None):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(required or []),
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    define_tool(
        "get_table_counts",
        "查询品牌、产品和评论三张表的数据总量。",
        {},
    ),

    define_tool(
        "get_top_brands_by_reviews",
        "仅查询品牌评论量排名。只有用户单独要求评论量排名时才使用；如果用户要求在评论量前N个品牌中找评分最高/最低，禁止调用本工具，直接调用 get_brand_rating_extremes 并传入 top_review_brands=N。",
        {
            "limit": {
                "type": "integer",
                "description": "返回数量，范围1到50。",
                "minimum": 1,
                "maximum": 50,
            }
        },
    ),

    define_tool(
        "get_top_products_by_reviews",
        "查询评论数量最多的产品排名。",
        {
            "limit": {
                "type": "integer",
                "description": "返回数量，范围1到50。",
                "minimum": 1,
                "maximum": 50,
            }
        },
    ),

    define_tool(
        "get_brand_rating_extremes",
        "查询品牌平均评分最高和最低的品牌。若限定评论量前N个品牌，直接调用本工具并传入 top_review_brands=N；本工具内部已完成前N品牌筛选，不要先调用 get_top_brands_by_reviews。",
        {
            "min_reviews": {
                "type": "integer",
                "description": "最低评论数量门槛。",
                "minimum": 1,
            },
            "top_review_brands": {
                "type": "integer",
                "description": "限定评论量前N个品牌，不传则查询全库。",
                "minimum": 1,
                "maximum": 50,
            },
        },
    ),

    define_tool(
        "get_review_trends",
        "查询评论数量、平均评分、推荐率和推荐数据覆盖率的时间趋势。用户未指定统计粒度时按年统计；明确要求月度趋势时按月统计。",
        {
            "granularity": {
                "type": "string",
                "enum": ["year", "month"],
                "description": "统计粒度：year 按年统计；month 按月统计。默认 year。",
            }
        },
    ),


    define_tool(
        "get_database_schema",
        "查询 PostgreSQL 数据库结构，包括数据表、视图、字段、数据类型、主键、外键、唯一约束和视图定义。用户询问数据库结构时使用。",
        {
            "schema_name": {
                "type": "string",
                "description": "PostgreSQL schema 名称，默认 public。",
                "default": "public",
                "pattern": "^[A-Za-z_][A-Za-z0-9_]*$",
            }
        },
    ),

    define_tool(
        "query_database_natural_language",
        "当现有固定数据库工具无法完成问题时使用：根据自然语言问题生成只读 PostgreSQL SQL，经安全校验和 GlowTrend 业务规则校验后执行，并返回 SQL、字段名、数据行、返回上限与截断标记。适用于自定义筛选、聚合、分组、复杂 JOIN 或固定工具不支持的统计。已有固定工具能完成的问题不要使用本工具，也不得与固定工具重复查询同一数据。",
        {
            "question": {
                "type": "string",
                "minLength": 1,
                "description": "完整、自包含的自然语言数据问题。请写清筛选条件、统计指标、分组维度、排序和数量限制等分析口径。不要传入 SQL 语句。",
            },
            "schema_name": {
                "type": "string",
                "description": "PostgreSQL schema 名称，默认 public。",
                "default": "public",
                "pattern": "^[A-Za-z_][A-Za-z0-9_]*$",
            },
        },
        required=["question"],
    ),
]


# ==========================================
# 3. 数据库结果格式化
# ==========================================

def format_rows(rows, columns):
    return [
        dict(zip(columns, row))
        for row in rows
    ]


def tool_get_table_counts():

    return format_rows(
        get_table_counts(),
        ["table_name", "total"],
    )


def tool_get_top_brands(limit=10):

    return format_rows(
        get_top_brands_by_reviews(limit),
        [
            "brand_name",
            "product_count",
            "review_count",
            "avg_rating",
        ],
    )


def tool_get_top_products(limit=10):

    return format_rows(
        get_top_products_by_reviews(limit),
        [
            "product_id",
            "product_name",
            "brand_name",
            "price_usd",
            "review_count",
            "avg_rating",
        ],
    )


def tool_get_brand_rating_extremes(
    min_reviews=1,
    top_review_brands=None,
):

    rows = get_brand_rating_extremes(
        min_reviews=min_reviews,
        top_review_brands=top_review_brands,
    )

    return {
        "scope": (
            "all_brands"
            if top_review_brands is None
            else "top_brands_by_review_count"
        ),
        "min_reviews": min_reviews,
        "top_review_brands": top_review_brands,
        "results": format_rows(
            rows,
            [
                "rating_type",
                "brand_name",
                "product_count",
                "review_count",
                "avg_rating",
            ],
        ),
    }


def tool_get_review_trends(granularity="year"):
    # 查询评论时间趋势，并在 Python 端预先计算确定性统计结果。
    # LLM 负责解释趋势；排名、总量、极值由 Python 计算。
    from decimal import Decimal

    if granularity not in ("year", "month"):
        raise ValueError("granularity 必须是 year 或 month")

    rows = get_review_trends(granularity)
    columns = [
        "period_start",
        "review_count",
        "avg_rating",
        "recommended_count",
        "not_recommended_count",
        "recommendation_response_count",
        "recommendation_rate_pct",
        "recommendation_coverage_pct",
    ]
    results = format_rows(rows, columns)

    def as_decimal(value):
        return None if value is None else Decimal(str(value))

    def review_count(item):
        return int(item["review_count"] or 0)

    def period_key(item):
        return str(item["period_start"])

    ranked_periods = sorted(
        results,
        key=lambda item: (-review_count(item), period_key(item)),
    )

    lowest_review_period = (
        min(results, key=lambda item: (review_count(item), period_key(item)))
        if results else None
    )

    rating_rows = [
        item for item in results
        if as_decimal(item.get("avg_rating")) is not None
    ]
    highest_avg_rating_period = (
        max(rating_rows, key=lambda item: (
            as_decimal(item["avg_rating"]), period_key(item)
        ))
        if rating_rows else None
    )
    lowest_avg_rating_period = (
        min(rating_rows, key=lambda item: (
            as_decimal(item["avg_rating"]), period_key(item)
        ))
        if rating_rows else None
    )

    recommendation_rows = [
        item for item in results
        if as_decimal(item.get("recommendation_rate_pct")) is not None
    ]
    highest_recommendation_rate_period = (
        max(recommendation_rows, key=lambda item: (
            as_decimal(item["recommendation_rate_pct"]), period_key(item)
        ))
        if recommendation_rows else None
    )
    lowest_recommendation_rate_period = (
        min(recommendation_rows, key=lambda item: (
            as_decimal(item["recommendation_rate_pct"]), period_key(item)
        ))
        if recommendation_rows else None
    )

    no_recommendation_data_periods = [
        period_key(item)
        for item in results
        if (
            item.get("recommendation_rate_pct") is None
            or int(item.get("recommendation_response_count") or 0) == 0
        )
    ]

    # 当前数据集的已知边界周期；这些周期不是完整自然周期。
    partial_periods = (
        ["2008-08", "2023-03"]
        if granularity == "month"
        else ["2008", "2023"]
    )

    summary = {
        "period_count": len(results),
        "total_review_count": sum(review_count(item) for item in results),
        "highest_review_period": ranked_periods[0] if ranked_periods else None,
        "lowest_review_period": lowest_review_period,
        "top_10_periods": ranked_periods[:10],
        "highest_avg_rating_period": highest_avg_rating_period,
        "lowest_avg_rating_period": lowest_avg_rating_period,
        "highest_recommendation_rate_period": highest_recommendation_rate_period,
        "lowest_recommendation_rate_period": lowest_recommendation_rate_period,
        "no_recommendation_data_periods": no_recommendation_data_periods,
        "partial_periods": partial_periods,
    }

    return {
        "granularity": granularity,
        "metric_definitions": {
            "period_start": "统计周期的开始日期",
            "review_count": "该时间段内的评论总数",
            "avg_rating": "该时间段内的平均评分",
            "recommended_count": "明确表示推荐的评论数",
            "not_recommended_count": "明确表示不推荐的评论数",
            "recommendation_response_count": "具有明确推荐状态的评论数",
            "recommendation_rate_pct": "在具有明确推荐状态的评论中，推荐评论所占的百分比",
            "recommendation_coverage_pct": "具有明确推荐状态的评论占全部评论的百分比",
        },
        "summary": summary,
        "results": results,
    }



def tool_get_database_schema(schema_name="public"):
    """查询 PostgreSQL 数据库结构。"""
    return get_database_schema(schema_name=schema_name)


def tool_query_database_natural_language(
    question,
    schema_name="public",
):
    """通过自然语言生成、校验并执行只读 SQL 查询。"""
    return query_database_natural_language(
        question=question,
        schema_name=schema_name,
    )


# ==========================================
# 4. 工具白名单
# ==========================================

TOOL_FUNCTIONS = {
    "get_table_counts": tool_get_table_counts,
    "get_top_brands_by_reviews": tool_get_top_brands,
    "get_top_products_by_reviews": tool_get_top_products,
    "get_brand_rating_extremes": tool_get_brand_rating_extremes,
    "get_review_trends": tool_get_review_trends,
    "get_database_schema": tool_get_database_schema,
    "query_database_natural_language": (
        tool_query_database_natural_language
    ),
}


def execute_tool(tool_name, arguments_json):

    if tool_name not in TOOL_FUNCTIONS:
        return json.dumps(
            {"error": "不允许调用该工具"},
            ensure_ascii=False,
        )

    try:

        arguments = (
            json.loads(arguments_json or "{}")
            if isinstance(arguments_json, str)
            else arguments_json
        )

        if not isinstance(arguments, dict):
            raise ValueError("工具参数必须是JSON对象")

        result = TOOL_FUNCTIONS[tool_name](
            **arguments
        )

        return json.dumps(
            result,
            ensure_ascii=False,
            default=str,
        )

    except Exception as exc:

        return json.dumps(
            {
                "error": "工具执行失败",
                "error_type": type(exc).__name__,
                "detail": str(exc),
            },
            ensure_ascii=False,
        )


# ==========================================
# 5. Agent 系统提示词
# ==========================================

SYSTEM_PROMPT = """
你是 GlowTrend 美妆消费数据研究 Agent。

你需要通过 PostgreSQL 数据库工具获取真实数据，
并使用中文提供准确、清晰的分析。

工具使用规则：

1. 查询数据总量使用 get_table_counts。
2. 用户单独要求品牌评论量排名时，使用 get_top_brands_by_reviews。
3. 查询产品评论量排名使用 get_top_products_by_reviews。
4. 查询品牌平均评分最高和最低值时，使用 get_brand_rating_extremes。
5. 查询评论量前N个品牌中的评分最高和最低值时，
   只调用一次 get_brand_rating_extremes，必须传入 top_review_brands=N。
6. 上述前N品牌评分极值查询，严禁先调用 get_top_brands_by_reviews。
   get_brand_rating_extremes 内部已经完成评论量前N品牌筛选。
7. 查询全库评分极值时，不传 top_review_brands。
8. 必须遵守用户指定的评论数量门槛；用户未指定时使用工具默认值。
9. 一个工具足以完成的查询，不得额外调用其他工具获取重复数据。
10. 查询评论数量、平均评分或推荐率随时间变化时，使用 get_review_trends。
11. 用户没有指定统计粒度时，默认使用 year；用户明确要求月度趋势或每月变化时，使用 month。
12. 评论趋势查询优先调用 get_review_trends 一次完成，不得为同一问题额外调用其他工具获取重复数据。
13. 用户询问数据库有哪些表、视图、字段、数据类型、
    主键、外键、唯一约束或视图定义时，使用 get_database_schema。
14. 用户未指定 schema 时，使用默认 public。
    用户明确指定其他 schema 时，传入对应 schema_name。
15. get_database_schema 只读取数据库元数据，不读取业务数据行。
    单纯的数据库结构查询只调用该工具，不得额外调用业务分析工具。
16. 已有固定工具能够完成的问题，必须优先使用固定工具。
    需要自定义筛选、聚合、分组、复杂 JOIN，或现有固定工具无法满足的问题，
    使用 query_database_natural_language。
17. 调用 query_database_natural_language 时，question 必须是完整、自包含的
    自然语言分析问题，写清筛选条件、统计指标、分组维度、排序和数量限制。
    不得在 question 中传入或要求执行原始 SQL。
18. 不允许对同一问题重复调用固定工具和 query_database_natural_language
    获取相同数据，也不得用多个工具重复获取相同数据。
19. 不允许自行编写、修改或执行原始 SQL。所有动态 SQL 必须经过
    query_database_natural_language 生成、校验并执行，不得尝试绕过工具
    直接访问数据库。
20. query_database_natural_language 返回的 sql 只是查询记录，不得据此
    自行改写或再次执行 SQL；必须依据返回的 rows、columns 和 validation 回答。
    validation 未全部通过或工具报错时，如实说明失败原因，不得编造数据。
21. query_database_natural_language 返回的 row_limit 是返回行数上限。
    truncated 为 true 表示结果已被截断；必须向用户明确说明只返回了部分结果，
    不得把部分结果描述为完整结果，也不得编造未返回的数据。

数据分析规则：

1. 不得编造数据库数据。
2. 不允许自行编写或执行原始 SQL；所有动态 SQL 必须通过
   query_database_natural_language 生成、校验并执行。
3. 必须区分评论量排名与评分排名。
4. highest 表示最高评分，lowest 表示最低评分。
5. 必须说明查询范围、统计粒度及必要的数据限制。
6. 工具报错或无结果时如实说明。
7. 评论数量不等于销量或市场份额。
8. 数据集评论时间范围为 2008-08-28 至 2023-03-21，
   不代表当前实时市场表现。
9. 不得将相关性解释为因果关系。
10. 不得仅凭评论数量推断样本具有代表性。
11. recommendation_rate_pct 只表示具有明确推荐状态的评论中的推荐比例，
    不得把缺失的 is_recommended 当作不推荐。
12. 必须结合 recommendation_coverage_pct 解释推荐率；
    覆盖率为 0% 或 recommendation_rate_pct 为 null 时，
    表示没有可用推荐状态数据，不代表推荐率为 0%。
13. 推荐率比较必须同时关注 recommendation_response_count，避免忽略样本量差异。
14. 2008 年和 2023 年均为不完整年度；月度统计中 2008-08 和 2023-03
    也是不完整月份。不得将不完整周期描述为完整周期。
15. 评论趋势反映数据集中的评论记录变化，不代表销量、市场份额或当前实时市场趋势。
16. get_review_trends 返回 summary 时，summary 是 Python 根据数据库结果计算的确定性统计：
    - 评论量最高/最低周期：使用 summary.highest_review_period /
      summary.lowest_review_period。
    - 评论量前十名：直接使用 summary.top_10_periods。
    - 平均评分最高/最低周期：使用对应的
      summary.highest_avg_rating_period / summary.lowest_avg_rating_period。
    - 推荐率最高/最低周期：使用对应的
      summary.highest_recommendation_rate_period /
      summary.lowest_recommendation_rate_period。
    - 不得重新手工排序、心算或改写这些排名及数值。
17. summary.top_10_periods 最多提供前十名。用户要求更多排名时，
    必须明确说明当前工具预计算的是前十名。
18. 不得自行对多行数据做容易出错的总量加总或比例计算。
    summary.total_review_count 仅代表当前查询范围内所有周期的总评论数；
    对于 summary 未提供的自定义子区间汇总，不得猜测或编造。
19. 展示趋势时可以引用 results 中的逐期数据，但必须准确保留原始数值；
    不得把推荐率、推荐覆盖率和平均评分混为一谈。
20. 品牌或跨产品整体平均评分规则必须统一：
    - 直接从 reviews 表统计时，使用 AVG(r.rating)。
    - 使用 product_review_stats 视图跨产品汇总时，必须按评论数量加权：
      SUM(actual_average_rating * actual_review_count)
      / NULLIF(SUM(actual_review_count), 0)。
    - 禁止直接 AVG(actual_average_rating)，不得让每个产品获得相同权重。
21. 使用动态查询工具时，必须延续上述评论统计口径、推荐率、
    推荐数据覆盖率、时间范围和不完整周期规则。
    注意 JOIN 可能造成重复计数；必要时使用 COUNT(DISTINCT ...)
    或先聚合再关联，并在回答中说明查询范围与限制。
22. 品牌产品数量 product_count 默认表示品牌关联的全部产品，
    包括没有任何评论的产品。品牌产品数量与评论指标联合统计时，
    必须使用 LEFT JOIN products 和 LEFT JOIN reviews，
    产品数量使用 COUNT(DISTINCT p.product_id)，
    实际评论数量使用 COUNT(r.review_id)，
    平均评分使用 AVG(r.rating)。禁止用 INNER JOIN reviews
    排除没有评论的产品。
    只有用户明确要求“有评论的产品数量”时，才使用
    COUNT(DISTINCT CASE WHEN r.review_id IS NOT NULL
                        THEN p.product_id END)。
    固定工具 get_top_brands_by_reviews 已按品牌全部产品数量口径统计。

Schema 元数据统计规则：

1. 回答字段总数时，使用 column_count。
2. 回答可空字段数量时，使用 nullable_column_count。
3. 回答非空字段数量时，使用 not_nullable_column_count。
4. 不得自行根据字段列表心算字段数量。
5. 优先使用 Schema Retriever 返回的确定性统计结果。

多轮对话规则：

1. 理解用户对上一轮查询结果的指代。
2. 如果已有对话数据足以回答，且用户没有要求刷新，可以复用上一轮结果。
3. 如果用户明确说“重新查询”“刷新数据”“再查一次”等，
   必须重新调用相应工具，不得只复述历史结果。
4. 如果需要新的数据库数据，调用相应工具。
5. 不得将不同查询范围、统计粒度或数据版本的结果混淆。

请使用中文回答。
"""


# ==========================================
# 6. Agent 查询意图识别与 LangGraph 节点一：LLM
# ==========================================

def is_top_brand_rating_extremes_query(messages):
    """识别“评论量前N个品牌中的评分最高/最低”类查询。

    这类查询由 get_brand_rating_extremes 一个工具即可完成，
    因此本轮不向模型提供 get_top_brands_by_reviews，避免重复调用。
    """

    user_text = ""
    for message in reversed(messages):
        if message.get("role") == "user":
            content = message.get("content", "")
            if isinstance(content, str):
                user_text = content
            break

    if not user_text:
        return False

    # 支持“前5个品牌”“评论量前五品牌”等阿拉伯数字和中文数字写法。
    top_n_pattern = (
        r"(?:评论量|评论数|评论数量).{0,8}前\s*[一二三四五六七八九十百\d]+\s*(?:个|的)?\s*品牌"
        r"|前\s*[一二三四五六七八九十百\d]+\s*(?:个|的)?\s*品牌"
    )
    asks_top_n_brands = re.search(top_n_pattern, user_text) is not None

    rating_extremes_pattern = (
        r"评分极值|评分最高|评分最低|平均评分最高|平均评分最低"
        r"|最高.{0,12}最低|最低.{0,12}最高"
    )
    asks_rating_extremes = re.search(rating_extremes_pattern, user_text) is not None

    return asks_top_n_brands and asks_rating_extremes


def agent_node(state: AgentState):

    print("\n[Graph] 进入 Agent 节点")

    client = get_client()

    # 对“前N品牌评分极值”问题隐藏冗余的品牌评论量排名工具。
    # 这是确定性约束，不只依赖模型遵守提示词。
    available_tools = TOOLS
    if is_top_brand_rating_extremes_query(state["messages"]):
        available_tools = [
            tool for tool in TOOLS
            if tool["function"]["name"] != "get_top_brands_by_reviews"
        ]
        print(
            "[Graph] 检测到前N品牌评分极值查询："
            "本轮仅使用评分极值工具完成筛选，已禁用冗余品牌排名工具"
        )

    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=state["messages"],
        tools=available_tools,
        tool_choice="auto",
        max_tokens=1500,
        extra_body={
            "thinking": {"type": "disabled"}
        },
    )

    message = response.choices[0].message

    assistant_message = message.model_dump(
        exclude_none=True
    )

    print("[Graph] Agent 决策完成")

    return {
        "messages": [assistant_message]
    }


# ==========================================
# 7. 条件路由：是否调用工具
# ==========================================

def should_continue(state: AgentState):

    last_message = state["messages"][-1]

    if last_message.get("tool_calls"):
        print("[Graph] 检测到工具调用请求")
        return "tools"

    print("[Graph] 无需调用工具，准备结束")

    return "end"


# ==========================================
# 8. LangGraph 节点二：执行工具
# ==========================================

def tool_node(state: AgentState):

    print("\n[Graph] 进入 Tool 节点")

    last_message = state["messages"][-1]

    tool_calls = last_message.get("tool_calls", [])

    tool_messages = []

    for tool_call in tool_calls:

        function_info = tool_call["function"]

        tool_name = function_info["name"]

        arguments = function_info.get(
            "arguments",
            "{}"
        )

        print(f"\n[Agent] 调用工具：{tool_name}")
        print(f"[Agent] 参数：{arguments}")

        result = execute_tool(
            tool_name,
            arguments
        )

        print(f"[Agent] 工具结果：{result}")

        tool_messages.append({
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": result,
        })

    return {
        "messages": tool_messages
    }


# ==========================================
# 9. 构建 LangGraph 工作流
# ==========================================

def build_graph():

    workflow = StateGraph(AgentState)

    # 注册节点
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)

    # 起点进入 Agent
    workflow.add_edge(START, "agent")

    # Agent 根据模型输出决定下一步
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )

    # 工具执行后返回 Agent
    workflow.add_edge("tools", "agent")

    # 使用内存检查点保存对话状态
    memory = MemorySaver()

    app = workflow.compile(
        checkpointer=memory
    )

    return app


# ==========================================
# 10. 命令行交互
# ==========================================

def main():

    graph = build_graph()

    # 每个会话使用独立 thread_id
    thread_id = uuid.uuid4().hex

    is_new_conversation = True

    round_count = 0

    print("=" * 60)
    print("GlowTrend AI Agent V0.5")
    print("=" * 60)

    print("技术架构：DeepSeek + LangGraph + PostgreSQL")
    print(f"已注册 {len(TOOLS)} 个数据库工具")
    print("已启用 LangGraph MemorySaver")
    print("输入 /reset 开始新对话")
    print("输入 exit 退出程序")

    while True:

        question = input("\n你：").strip()

        if question.lower() in (
            "exit", "quit", "q"
        ):

            print("\nGlowTrend Agent 已退出")
            break

        if question == "/reset":

            thread_id = uuid.uuid4().hex

            is_new_conversation = True

            round_count = 0

            print("对话记忆已清空，可以开始新对话。")

            continue

        if not question:
            continue

        try:

            print("\nGlowTrend 正在分析...\n")

            messages = []

            # 新会话才初始化系统提示词
            if is_new_conversation:

                messages.append({
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                })

            messages.append({
                "role": "user",
                "content": question,
            })

            config = {
                "configurable": {
                    "thread_id": thread_id
                },
                "recursion_limit": 20,
            }

            result = graph.invoke(
                {
                    "messages": messages
                },
                config=config,
            )

            is_new_conversation = False

            round_count += 1

            # 提取最后一次有效的 Agent 回答
            answer = None

            for message in reversed(result["messages"]):

                if (
                    message.get("role") == "assistant"
                    and not message.get("tool_calls")
                    and message.get("content")
                ):

                    answer = message["content"]
                    break

            print("\nGlowTrend：")

            print(
                answer or "模型没有返回有效文本。"
            )

            print(
                f"\n[Memory] 当前保存 {round_count} 轮对话"
            )

        except Exception as exc:

            print(
                f"\n运行失败：{type(exc).__name__}: {exc}"
            )


if __name__ == "__main__":
    main()
