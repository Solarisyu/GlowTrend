
import json
from types import SimpleNamespace

from app import graph_agent


# ==========================================
# 1. Agent 工具调用路由测试
# ==========================================

def test_should_continue_with_tool_call():

    state = {
        "messages": [
            {
                "role": "assistant",
                "tool_calls": [
                    {"id": "call_001"}
                ],
            }
        ]
    }

    result = graph_agent.should_continue(state)

    assert result == "tools"


# ==========================================
# 2. Agent 无需调用工具测试
# ==========================================

def test_should_continue_without_tool_call():

    state = {
        "messages": [
            {
                "role": "assistant",
                "content": "这是最终回答",
            }
        ]
    }

    result = graph_agent.should_continue(state)

    assert result == "end"


# ==========================================
# 3. 工具白名单安全测试
# ==========================================

def test_execute_tool_rejects_unknown_tool():

    result = graph_agent.execute_tool(
        "unknown_tool",
        "{}",
    )

    result = json.loads(result)

    assert result["error"] == "不允许调用该工具"


# ==========================================
# 4. LangGraph 完整工具调用流程测试
# ==========================================

def test_graph_tool_call_flow(monkeypatch):

    fake_tool_result = json.dumps(
        {
            "brands": 304,
            "products": 8494,
            "reviews": 1094411,
        },
        ensure_ascii=False,
    )

    call_count = {"agent": 0}

    # 模拟 LLM，不调用真实 API
    def fake_agent_node(state):

        call_count["agent"] += 1

        # 第一次：要求调用数据库工具
        if call_count["agent"] == 1:

            return {
                "messages": [
                    {
                        "role": "assistant",
                        "tool_calls": [
                            {
                                "id": "call_test_001",
                                "type": "function",
                                "function": {
                                    "name": "get_table_counts",
                                    "arguments": "{}",
                                },
                            }
                        ],
                    }
                ]
            }

        # 第二次：检查是否收到了工具结果
        tool_messages = [
            message
            for message in state["messages"]
            if message.get("role") == "tool"
        ]

        assert len(tool_messages) == 1
        assert tool_messages[0]["content"] == fake_tool_result

        return {
            "messages": [
                {
                    "role": "assistant",
                    "content": "数据库表数量查询成功。",
                }
            ]
        }

    # 替换真实 Agent 节点
    monkeypatch.setattr(
        graph_agent,
        "agent_node",
        fake_agent_node,
    )

    # 替换真实工具执行，避免访问数据库
    monkeypatch.setattr(
        graph_agent,
        "execute_tool",
        lambda tool_name, arguments: fake_tool_result,
    )

    # 构建真实 LangGraph 工作流
    app = graph_agent.build_graph()

    result = app.invoke(
        {
            "messages": [
                {
                    "role": "system",
                    "content": "测试系统",
                },
                {
                    "role": "user",
                    "content": "查询数据库表数量",
                },
            ]
        },
        config={
            "configurable": {
                "thread_id": "pytest-agent-flow",
            },
            "recursion_limit": 10,
        },
    )

    # 检查最终回答
    assert result["messages"][-1]["role"] == "assistant"

    assert (
        result["messages"][-1]["content"]
        == "数据库表数量查询成功。"
    )

    # Agent 应该执行两次
    assert call_count["agent"] == 2


# ==========================================
# 5. Schema Retriever Agent 集成测试
# ==========================================

def test_database_schema_tool_is_registered():

    tool_names = [
        item["function"]["name"]
        for item in graph_agent.TOOLS
    ]

    assert "get_database_schema" in tool_names
    assert "get_database_schema" in graph_agent.TOOL_FUNCTIONS

    schema_tool = next(
        item for item in graph_agent.TOOLS
        if item["function"]["name"] == "get_database_schema"
    )

    parameters = schema_tool["function"]["parameters"]

    assert "schema_name" in parameters["properties"]
    assert "schema_name" not in parameters["required"]


def test_execute_database_schema_tool_uses_default_schema(monkeypatch):

    captured = {}

    fake_result = {
        "schema": "public",
        "relation_count": 1,
        "table_count": 1,
        "view_count": 0,
        "relations": [],
    }

    def fake_get_database_schema(schema_name="public"):
        captured["schema_name"] = schema_name
        return fake_result

    monkeypatch.setattr(
        graph_agent,
        "get_database_schema",
        fake_get_database_schema,
    )

    result = graph_agent.execute_tool(
        "get_database_schema",
        "{}",
    )

    result = json.loads(result)

    assert captured["schema_name"] == "public"
    assert result == fake_result


def test_execute_database_schema_tool_accepts_custom_schema(monkeypatch):

    captured = {}

    def fake_get_database_schema(schema_name="public"):
        captured["schema_name"] = schema_name
        return {
            "schema": schema_name,
            "relation_count": 0,
            "table_count": 0,
            "view_count": 0,
            "relations": [],
        }

    monkeypatch.setattr(
        graph_agent,
        "get_database_schema",
        fake_get_database_schema,
    )

    result = graph_agent.execute_tool(
        "get_database_schema",
        '{"schema_name": "analytics"}',
    )

    result = json.loads(result)

    assert captured["schema_name"] == "analytics"
    assert result["schema"] == "analytics"


# ==========================================
# 6. 动态自然语言查询工具集成
# ==========================================

def test_natural_language_query_tool_is_registered():

    tool_names = [
        item["function"]["name"]
        for item in graph_agent.TOOLS
    ]

    assert "query_database_natural_language" in tool_names
    assert (
        "query_database_natural_language"
        in graph_agent.TOOL_FUNCTIONS
    )
    assert callable(
        graph_agent.TOOL_FUNCTIONS[
            "query_database_natural_language"
        ]
    )

    tool = next(
        item for item in graph_agent.TOOLS
        if item["function"]["name"]
        == "query_database_natural_language"
    )

    parameters = tool["function"]["parameters"]

    assert "question" in parameters["properties"]
    assert "question" in parameters["required"]
    assert "schema_name" in parameters["properties"]
    assert "schema_name" not in parameters["required"]
    assert (
        parameters["properties"]["schema_name"]["default"]
        == "public"
    )
    assert parameters["additionalProperties"] is False


def test_tool_definitions_match_whitelist():

    tool_names = {
        item["function"]["name"]
        for item in graph_agent.TOOLS
    }

    assert tool_names == set(graph_agent.TOOL_FUNCTIONS)
    assert len(graph_agent.TOOLS) == len(
        graph_agent.TOOL_FUNCTIONS
    )


def test_original_fixed_tools_are_preserved():

    expected = {
        "get_table_counts",
        "get_top_brands_by_reviews",
        "get_top_products_by_reviews",
        "get_brand_rating_extremes",
        "get_review_trends",
        "get_database_schema",
        "query_database_natural_language",
    }

    tool_names = {
        item["function"]["name"]
        for item in graph_agent.TOOLS
    }

    assert expected <= tool_names


def test_execute_natural_language_query_tool(monkeypatch):

    captured = {}
    fake_result = {
        "sql": "SELECT * FROM brands LIMIT 5",
        "columns": ["brand_name"],
        "rows": [{"brand_name": "A"}],
        "row_count": 1,
        "truncated": False,
        "validation": {"validated": True},
    }

    def fake_query(question, schema_name="public"):
        captured["question"] = question
        captured["schema_name"] = schema_name
        return fake_result

    monkeypatch.setattr(
        graph_agent,
        "query_database_natural_language",
        fake_query,
    )

    result = graph_agent.execute_tool(
        "query_database_natural_language",
        json.dumps(
            {
                "question": "按评论量列出前五个品牌",
                "schema_name": "analytics",
            },
            ensure_ascii=False,
        ),
    )

    assert captured["question"] == "按评论量列出前五个品牌"
    assert captured["schema_name"] == "analytics"
    assert json.loads(result) == fake_result


def test_execute_natural_language_query_tool_defaults_schema(
    monkeypatch,
):

    captured = {}

    def fake_query(question, schema_name="public"):
        captured["schema_name"] = schema_name
        return {"question": question}

    monkeypatch.setattr(
        graph_agent,
        "query_database_natural_language",
        fake_query,
    )

    result = graph_agent.execute_tool(
        "query_database_natural_language",
        json.dumps({"question": "查询品牌"}, ensure_ascii=False),
    )

    assert captured["schema_name"] == "public"
    assert json.loads(result) == {"question": "查询品牌"}


def test_execute_natural_language_query_tool_requires_question():

    result = graph_agent.execute_tool(
        "query_database_natural_language",
        "{}",
    )

    result = json.loads(result)

    assert result["error"] == "工具执行失败"
    assert result["error_type"] == "TypeError"


def test_execute_natural_language_query_tool_rejects_sql_argument():

    result = graph_agent.execute_tool(
        "query_database_natural_language",
        json.dumps(
            {
                "question": "查询品牌",
                "sql": "DROP TABLE reviews",
            },
            ensure_ascii=False,
        ),
    )

    result = json.loads(result)

    assert result["error"] == "工具执行失败"
    assert result["error_type"] == "TypeError"


def test_agent_node_exposes_fixed_and_dynamic_tools(monkeypatch):

    captured = {}

    class FakeMessage:

        def model_dump(self, **kwargs):
            return {
                "role": "assistant",
                "content": "好的",
            }

    def fake_create(**kwargs):
        captured["tools"] = kwargs["tools"]
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=FakeMessage()
                )
            ]
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )

    monkeypatch.setattr(
        graph_agent,
        "get_client",
        lambda: fake_client,
    )

    graph_agent.agent_node(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "按品类统计平均评分和评论数量",
                }
            ]
        }
    )

    tool_names = {
        item["function"]["name"]
        for item in captured["tools"]
    }

    assert "query_database_natural_language" in tool_names
    assert "get_review_trends" in tool_names
    assert "get_table_counts" in tool_names


def test_agent_node_keeps_dynamic_tool_when_hiding_redundant_fixed_tool(
    monkeypatch,
):

    captured = {}

    class FakeMessage:

        def model_dump(self, **kwargs):
            return {"role": "assistant", "content": "好的"}

    def fake_create(**kwargs):
        captured["tools"] = kwargs["tools"]
        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=FakeMessage())
            ]
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )

    monkeypatch.setattr(
        graph_agent,
        "get_client",
        lambda: fake_client,
    )

    graph_agent.agent_node(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "评论量前5个品牌中平均评分最高的是谁",
                }
            ]
        }
    )

    tool_names = {
        item["function"]["name"]
        for item in captured["tools"]
    }

    assert "get_top_brands_by_reviews" not in tool_names
    assert "get_brand_rating_extremes" in tool_names
    assert "query_database_natural_language" in tool_names


def test_system_prompt_tool_selection_and_business_rules():

    prompt = graph_agent.SYSTEM_PROMPT

    assert "query_database_natural_language" in prompt
    assert (
        "已有固定工具能够完成的问题，必须优先使用固定工具"
        in prompt
    )
    assert "不允许自行编写、修改或执行原始 SQL" in prompt
    assert "不得编造数据库数据" in prompt
    assert "truncated" in prompt

    # 原有业务口径不能被删除或放宽。
    assert "recommendation_coverage_pct" in prompt
    assert "2008 年和 2023 年均为不完整年度" in prompt
    assert "2008-08" in prompt
    assert "2023-03" in prompt
    assert "AVG(r.rating)" in prompt
    assert (
        "SUM(actual_average_rating * actual_review_count)"
        in prompt
    )


def test_system_prompt_product_count_semantics():

    prompt = graph_agent.SYSTEM_PROMPT

    assert "product_count" in prompt
    assert "包括没有任何评论的产品" in prompt
    assert "LEFT JOIN products" in prompt
    assert "LEFT JOIN reviews" in prompt
    assert "COUNT(DISTINCT p.product_id)" in prompt
    assert "COUNT(r.review_id)" in prompt
    assert "AVG(r.rating)" in prompt
    assert (
        "COUNT(DISTINCT CASE WHEN r.review_id IS NOT NULL"
        in prompt
    )
    assert "INNER JOIN reviews" in prompt

    # 原有规则仍然保留。
    assert "recommendation_rate_pct" in prompt
    assert "recommendation_coverage_pct" in prompt
    assert "2008 年和 2023 年均为不完整年度" in prompt
