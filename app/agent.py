
import json

from app.llm import get_client
from app.tools.sql_tools import (
    get_table_counts,
    get_top_brands_by_reviews,
    get_top_products_by_reviews,
    get_brand_rating_extremes,
)


# ==========================================
# 1. 注册 Agent 工具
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


LIMIT_PARAMETER = {
    "limit": {
        "type": "integer",
        "description": "返回数量，默认10",
        "minimum": 1,
        "maximum": 50,
    }
}


TOOLS = [
    define_tool(
        "get_table_counts",
        "查询数据库中的品牌、产品和评论总量",
        {},
    ),

    define_tool(
        "get_top_brands_by_reviews",
        "按照评论数量查询品牌排名",
        LIMIT_PARAMETER,
    ),

    define_tool(
        "get_top_products_by_reviews",
        "按照评论数量查询产品排名",
        LIMIT_PARAMETER,
    ),

    define_tool(
        "get_brand_rating_extremes",
        "查询指定范围内平均评分最高和最低的品牌",
        {
            "min_reviews": {
                "type": "integer",
                "description": "最低评论数量要求，默认1",
                "minimum": 1,
            },
            "top_review_brands": {
                "type": "integer",
                "description": (
                    "限制在评论量前N个品牌内。"
                    "不传此参数表示查询全库。"
                ),
                "minimum": 1,
                "maximum": 50,
            },
        },
    ),
]


# ==========================================
# 2. 数据结果转换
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
# 3. 工具白名单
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

        arguments = json.loads(
            arguments_json or "{}"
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
            },
            ensure_ascii=False,
        )


# ==========================================
# 4. Agent 系统提示词
# ==========================================

SYSTEM_PROMPT = """
你是 GlowTrend 美妆消费数据研究 Agent。

你的任务是调用 PostgreSQL 数据库工具，
获取真实数据并提供准确、清晰的中文分析。

工具使用规则：

1. 查询数据库总量：
   使用 get_table_counts。

2. 查询品牌评论量排名：
   使用 get_top_brands_by_reviews。

3. 查询产品评论量排名：
   使用 get_top_products_by_reviews。

4. 查询品牌最高或最低评分：
   使用 get_brand_rating_extremes。

5. 查询评论量前N名品牌的评分极值：
   设置 top_review_brands=N。

6. 查询全库评分极值：
   不传 top_review_brands。

7. 必须遵守用户指定的评论数量门槛。
   未指定时默认 min_reviews=1，
   并提醒小样本可能影响评分代表性。

数据分析规则：

1. 不允许编造数据库数字。

2. 不允许自行生成和执行SQL。

3. 必须区分评论量排名与评分排名。

4. highest表示最高评分，
   lowest表示最低评分。

5. 必须说明查询范围和评论数量门槛。

6. 如果工具返回错误或空结果，
   如实说明。

7. 评论数量不等于销量或市场份额。

8. 数据集评论时间范围为
   2008-08-28至2023-03-21，
   不代表当前实时市场表现。

9. 区分数据事实与推测，
   不要将相关性解释为因果关系。

10. 如果需要多个工具，可以依次调用。

多轮对话规则：

1. 认真参考此前的对话历史。

2. 如果用户使用“它们”“这些品牌”
   “刚才的产品”等指代词，
   根据历史对话判断具体对象。

3. 如果用户是在追问上一轮的分析，
   不要无故要求用户重复提供信息。

4. 涉及新的数据库事实时，
   仍然必须调用对应工具获取真实数据。

5. 如果历史信息不足以确定用户指代，
   应当主动询问，而不是猜测。

请使用中文回答，提供关键数据和简洁分析。
"""


# ==========================================
# 5. 多轮对话记忆
# ==========================================

# 每个元素代表一轮完整对话
conversation_history = []

# 最多保留最近6轮完整对话
MAX_HISTORY_TURNS = 6


def answer_question(question):

    global conversation_history

    client = get_client()

    # 创建本轮消息
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        }
    ]

    # 加入此前的对话历史
    for turn in conversation_history:
        messages.extend(turn)

    # 记录当前轮开始的位置
    messages.append({
        "role": "user",
        "content": question,
    })

    current_turn_start = len(messages) - 1

    max_rounds = 5

    for round_number in range(max_rounds):

        response = client.chat.completions.create(
            model="deepseek-flash",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=1500,
            extra_body={
                "thinking": {"type": "disabled"}
            },
        )

        assistant_message = response.choices[0].message

        # ==================================
        # 模型不再调用工具，生成最终回答
        # ==================================

        if not assistant_message.tool_calls:

            answer = (
                assistant_message.content
                or "模型没有返回文本。"
            )

            # 保存最终回答
            messages.append({
                "role": "assistant",
                "content": answer,
            })

            # 只保存本轮对话
            current_turn = messages[current_turn_start:]

            conversation_history.append(
                current_turn
            )

            # 只保留最近6轮
            conversation_history = (
                conversation_history[-MAX_HISTORY_TURNS:]
            )

            return answer

        # ==================================
        # 保存模型的工具调用请求
        # ==================================

        messages.append(
            assistant_message.model_dump(
                exclude_none=True
            )
        )

        # ==================================
        # 执行工具
        # ==================================

        for tool_call in assistant_message.tool_calls:

            tool_name = tool_call.function.name

            arguments = tool_call.function.arguments

            print(
                f"\n[Agent] 调用工具：{tool_name}"
            )

            print(
                f"[Agent] 参数：{arguments}"
            )

            result = execute_tool(
                tool_name,
                arguments,
            )

            print(
                f"[Agent] 工具结果：{result}"
            )

            # 将工具结果加入上下文
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    return "工具调用轮数超过限制，请简化问题后重试。"


# ==========================================
# 6. 命令行交互
# ==========================================

def main():

    print("=" * 60)
    print("GlowTrend AI Agent V0.3")
    print("=" * 60)

    print("已连接 DeepSeek 和 PostgreSQL")
    print("已注册4个数据库分析工具")
    print("已启用多轮对话记忆")
    print("输入 /reset 可以清空对话记忆")
    print("输入 exit 可以退出程序")

    while True:

        question = input("\n你：").strip()

        if question.lower() in (
            "exit", "quit", "q"
        ):

            print("GlowTrend Agent 已退出")
            break

        # 清空对话记忆
        if question.lower() == "/reset":

            conversation_history.clear()

            print("对话记忆已清空，可以开始新对话。")
            continue

        if not question:
            continue

        try:

            print("\nGlowTrend 正在分析...\n")

            answer = answer_question(question)

            print("\nGlowTrend：")
            print(answer)

            print(
                f"\n[Memory] 当前保存"
                f"{len(conversation_history)}轮对话"
            )

        except Exception as exc:

            print(
                f"\n运行失败：{type(exc).__name__}: {exc}"
            )


if __name__ == "__main__":
    main()
