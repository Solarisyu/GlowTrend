
import json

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
