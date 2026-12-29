
import json
import operator
import re
import uuid

from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.llm import get_client

from app.tools.sql_tools import (
    get_table_counts,
    get_top_brands_by_reviews,
    get_top_products_by_reviews,
    get_brand_rating_extremes,
)


# ==========================================
# 1. Agent 状态定义
# ==========================================

class AgentState(TypedDict):
    messages: Annotated[list[dict], operator.add]


# ==========================================
# 2. 注册数据库工具
# ==========================================

def define_tool(name, description, properties):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": [],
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


# ==========================================
# 4. 工具白名单
# ==========================================

TOOL_FUNCTIONS = {
    "get_table_counts": tool_get_table_counts,
    "get_top_brands_by_reviews": tool_get_top_brands,
    "get_top_products_by_reviews": tool_get_top_products,
    "get_brand_rating_extremes": tool_get_brand_rating_extremes,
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
   get_brand_rating_extremes 内部已经完成评论量前N品牌筛选，
   不需要也不得额外查询品牌排名。
7. 查询全库评分极值时，不传 top_review_brands。
8. 必须遵守用户指定的评论数量门槛；用户未指定时使用工具默认值。
9. 一个工具足以完成的查询，不得额外调用其他工具获取重复数据。

数据分析规则：

1. 不得编造数据库数据。
2. 不允许自行编写或执行 SQL。
3. 必须区分评论量排名与评分排名。
4. highest 表示最高评分，lowest 表示最低评分。
5. 必须说明查询范围和评论数量门槛。
6. 工具报错或无结果时如实说明。
7. 评论数量不等于销量或市场份额。
8. 数据集评论时间范围为
   2008-08-28 至 2023-03-21，
   不代表当前实时市场表现。
9. 不得将相关性解释为因果关系。
10. 不得仅凭评论数量推断样本具有代表性。

多轮对话规则：

1. 理解用户对上一轮查询结果的指代。
2. 如果已有对话数据足以回答，不必重复查询。
3. 如果需要新的数据库数据，调用相应工具。
4. 不得将不同查询范围的数据混淆。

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
    print("GlowTrend AI Agent V0.4")
    print("=" * 60)

    print("技术架构：DeepSeek + LangGraph + PostgreSQL")
    print("已注册4个数据库分析工具")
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
