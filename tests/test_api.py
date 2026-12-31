
import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app import graph_agent
from app import main as api_main


class DummyGraph:
    """只用于不触发 Agent 调用的测试（健康检查、CORS、文档）。"""

    def get_state(self, config):
        raise AssertionError("该测试不应访问 Agent 状态")

    def invoke(self, state, config):
        raise AssertionError("该测试不应调用 Agent")


def make_scripted_agent(records):
    """创建记录每轮消息并返回固定回答的假 Agent 节点。"""

    def fake_agent_node(state):

        messages = [
            dict(message)
            for message in state["messages"]
        ]
        records.append(messages)

        user_text = ""

        for message in reversed(messages):
            if message.get("role") == "user":
                user_text = message.get("content", "")
                break

        return {
            "messages": [
                {
                    "role": "assistant",
                    "content": f"回答：{user_text}",
                }
            ]
        }

    return fake_agent_node


def make_client_with_real_graph(monkeypatch, records):
    """使用真实 build_graph()/MemorySaver，但替换 Agent 节点。"""

    monkeypatch.setattr(
        graph_agent,
        "agent_node",
        make_scripted_agent(records),
    )

    graph = graph_agent.build_graph()
    app = api_main.create_app(graph=graph)
    return TestClient(app)


def make_plain_client():
    return TestClient(
        api_main.create_app(graph=DummyGraph())
    )


# ==========================================
# 1. 健康检查与文档
# ==========================================

def test_health_check():

    client = make_plain_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "GlowTrend API",
    }


def test_swagger_docs_available():

    client = make_plain_client()

    docs = client.get("/docs")
    openapi = client.get("/openapi.json")

    assert docs.status_code == 200
    assert openapi.status_code == 200

    paths = openapi.json()["paths"]

    assert "/health" in paths
    assert "/api/chat" in paths


# ==========================================
# 2. 正常聊天与响应结构
# ==========================================

def test_chat_returns_new_uuid_and_expected_json(monkeypatch):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    response = client.post(
        "/api/chat",
        json={"message": "  查询数据库表数量  "},
    )

    assert response.status_code == 200

    body = response.json()

    assert set(body) == {
        "success",
        "conversation_id",
        "answer",
        "query_records",
    }
    assert body["success"] is True
    assert body["answer"] == "回答：查询数据库表数量"
    assert body["query_records"] == []
    assert uuid.UUID(body["conversation_id"])

    # 新会话只注入一次 SYSTEM_PROMPT，并且消息已去掉首尾空白。
    assert records[0][0] == {
        "role": "system",
        "content": graph_agent.SYSTEM_PROMPT,
    }
    assert records[0][1] == {
        "role": "user",
        "content": "查询数据库表数量",
    }


def test_chat_accepts_custom_conversation_id(monkeypatch):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    response = client.post(
        "/api/chat",
        json={
            "message": "你好",
            "conversation_id": "frontend-conv-1",
        },
    )

    assert response.status_code == 200
    assert (
        response.json()["conversation_id"]
        == "frontend-conv-1"
    )

    # 客户端指定的新会话同样只初始化一次系统提示词。
    assert records[0][0]["role"] == "system"
    assert records[0][1]["role"] == "user"


# ==========================================
# 3. 连续多轮对话
# ==========================================

def test_multi_turn_reuses_checkpoint_without_repeating_system(
    monkeypatch,
):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    first = client.post(
        "/api/chat",
        json={"message": "第一轮问题"},
    )

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/chat",
        json={
            "message": "第二轮问题",
            "conversation_id": conversation_id,
        },
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert (
        second.json()["conversation_id"]
        == conversation_id
    )
    assert second.json()["answer"] == "回答：第二轮问题"

    second_turn_messages = records[1]
    roles = [
        message["role"]
        for message in second_turn_messages
    ]

    assert roles == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert roles.count("system") == 1
    assert second_turn_messages[0]["content"] == (
        graph_agent.SYSTEM_PROMPT
    )
    assert second_turn_messages[-1] == {
        "role": "user",
        "content": "第二轮问题",
    }


def test_different_conversations_do_not_share_history(
    monkeypatch,
):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    first_a = client.post(
        "/api/chat",
        json={"message": "A 问题一"},
    )
    first_b = client.post(
        "/api/chat",
        json={"message": "B 问题一"},
    )

    conversation_a = first_a.json()["conversation_id"]
    conversation_b = first_b.json()["conversation_id"]

    assert conversation_a != conversation_b

    second_a = client.post(
        "/api/chat",
        json={
            "message": "A 问题二",
            "conversation_id": conversation_a,
        },
    )

    assert second_a.status_code == 200

    # records 顺序：A 第一轮、B 第一轮、A 第二轮。
    a_second_turn = records[2]
    user_messages = [
        message["content"]
        for message in a_second_turn
        if message["role"] == "user"
    ]

    assert user_messages == [
        "A 问题一",
        "A 问题二",
    ]
    assert all(
        "B 问题一" not in message.get("content", "")
        for message in a_second_turn
        if message["role"] == "user"
    )
    assert (
        sum(
            message["role"] == "system"
            for message in a_second_turn
        )
        == 1
    )


# ==========================================
# 4. 输入校验
# ==========================================

@pytest.mark.parametrize(
    "message",
    ["", "   ", "\n\t "],
)
def test_empty_message_is_rejected(
    monkeypatch,
    message,
):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    response = client.post(
        "/api/chat",
        json={"message": message},
    )

    assert response.status_code == 422
    assert records == []


def test_too_long_message_is_rejected(monkeypatch):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    response = client.post(
        "/api/chat",
        json={
            "message": "a"
            * (api_main.MAX_MESSAGE_LENGTH + 1)
        },
    )

    assert response.status_code == 422
    assert records == []


def test_max_length_message_is_accepted(monkeypatch):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    message = "a" * api_main.MAX_MESSAGE_LENGTH

    response = client.post(
        "/api/chat",
        json={"message": message},
    )

    assert response.status_code == 200
    assert len(records[0][1]["content"]) == (
        api_main.MAX_MESSAGE_LENGTH
    )


@pytest.mark.parametrize(
    "conversation_id",
    [
        "",
        "bad id with spaces",
        "../other",
        "x" * 101,
    ],
)
def test_invalid_conversation_id_is_rejected(
    monkeypatch,
    conversation_id,
):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    response = client.post(
        "/api/chat",
        json={
            "message": "你好",
            "conversation_id": conversation_id,
        },
    )

    assert response.status_code == 422
    assert records == []


@pytest.mark.parametrize(
    "extra_fields",
    [
        {"sql": "DROP TABLE reviews"},
        {"schema_name": "pg_catalog"},
        {"query": "SELECT * FROM reviews"},
    ],
)
def test_client_cannot_pass_sql_or_schema(
    monkeypatch,
    extra_fields,
):

    records = []
    client = make_client_with_real_graph(
        monkeypatch,
        records,
    )

    response = client.post(
        "/api/chat",
        json={
            "message": "你好",
            **extra_fields,
        },
    )

    assert response.status_code == 422
    assert records == []


# ==========================================
# 5. Agent 异常处理
# ==========================================

def test_agent_exception_returns_generic_500(monkeypatch):

    def failing_agent_node(state):
        raise RuntimeError(
            "secret api_key=test-secret-password"
        )

    monkeypatch.setattr(
        graph_agent,
        "agent_node",
        failing_agent_node,
    )

    graph = graph_agent.build_graph()
    app = api_main.create_app(graph=graph)
    client = TestClient(app)

    response = client.post(
        "/api/chat",
        json={"message": "你好"},
    )

    assert response.status_code == 500
    assert response.headers["content-type"].startswith(
        "application/json"
    )
    assert response.json() == {
        "detail": "Agent 调用失败，请稍后重试。",
    }
    assert "secret" not in response.text
    assert "Traceback" not in response.text
    assert "test-secret-password" not in response.text


def test_invalid_agent_result_returns_generic_500(monkeypatch):

    def empty_answer_agent_node(state):
        return {
            "messages": [
                {
                    "role": "assistant",
                    "content": "",
                }
            ]
        }

    monkeypatch.setattr(
        graph_agent,
        "agent_node",
        empty_answer_agent_node,
    )

    graph = graph_agent.build_graph()
    app = api_main.create_app(graph=graph)
    client = TestClient(app)

    response = client.post(
        "/api/chat",
        json={"message": "你好"},
    )

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Agent 调用失败，请稍后重试。",
    }


# ==========================================
# 6. 动态查询记录提取
# ==========================================

def test_dynamic_query_record_is_returned(monkeypatch):

    tool_payload = {
        "sql": "SELECT brand_name FROM brands LIMIT 5",
        "columns": ["brand_name"],
        "row_count": 1,
        "rows": [{"brand_name": "A"}],
        "row_limit": 200,
        "truncated": False,
        "validation": {
            "validated": True,
            "security_validated": True,
            "business_validated": True,
            "revalidated_before_execution": True,
            "generation_attempts": 1,
            "retry_count": 0,
        },
    }

    calls = {"agent": 0, "tool": 0}

    def scripted_agent_node(state):

        calls["agent"] += 1

        if calls["agent"] == 1:
            return {
                "messages": [
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_001",
                                "type": "function",
                                "function": {
                                    "name": (
                                        "query_database_natural_language"
                                    ),
                                    "arguments": json.dumps(
                                        {
                                            "question": "查询前五个品牌",
                                        },
                                        ensure_ascii=False,
                                    ),
                                },
                            }
                        ],
                    }
                ]
            }

        return {
            "messages": [
                {
                    "role": "assistant",
                    "content": "查询完成。",
                }
            ]
        }

    def fake_execute_tool(tool_name, arguments):

        calls["tool"] += 1

        assert (
            tool_name
            == "query_database_natural_language"
        )

        return json.dumps(
            tool_payload,
            ensure_ascii=False,
        )

    monkeypatch.setattr(
        graph_agent,
        "agent_node",
        scripted_agent_node,
    )
    monkeypatch.setattr(
        graph_agent,
        "execute_tool",
        fake_execute_tool,
    )

    graph = graph_agent.build_graph()
    app = api_main.create_app(graph=graph)
    client = TestClient(app)

    response = client.post(
        "/api/chat",
        json={"message": "查询前五个品牌"},
    )

    assert response.status_code == 200
    assert calls["agent"] == 2
    assert calls["tool"] == 1

    body = response.json()

    assert body["answer"] == "查询完成。"
    assert body["query_records"] == [tool_payload]


# ==========================================
# 7. CORS
# ==========================================

@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
)
def test_cors_allows_local_react_origins(origin):

    client = make_plain_client()

    response = client.options(
        "/api/chat",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert (
        response.headers.get(
            "access-control-allow-origin"
        )
        == origin
    )


def test_cors_rejects_unknown_origin():

    client = make_plain_client()

    response = client.options(
        "/api/chat",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 400
    assert (
        response.headers.get(
            "access-control-allow-origin"
        )
        is None
    )
