
import json
import sys
import uuid
from pathlib import Path
from datetime import datetime

# 项目根目录
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.graph_agent import build_graph


# ==========================================
# 1. 通用辅助函数
# ==========================================

def get_value(obj, key, default=None):
    """兼容字典和对象形式的消息"""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def normalize_args(raw):
    """统一工具参数格式"""
    if raw is None:
        return {}

    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return {"_raw": raw}

    return raw if isinstance(raw, dict) else {}


# ==========================================
# 2. 提取 Agent 实际工具调用
# ==========================================

def extract_tool_calls(result):

    messages = get_value(result, "messages", []) or []
    actual_calls = []

    for message in messages:

        calls = get_value(message, "tool_calls", []) or []

        for call in calls:

            function = get_value(call, "function", {}) or {}

            name = (
                get_value(call, "name")
                or get_value(function, "name")
            )

            raw_args = get_value(call, "args")

            if raw_args is None:
                raw_args = get_value(function, "arguments")

            actual_calls.append({
                "name": name,
                "args": normalize_args(raw_args)
            })

    return actual_calls


# ==========================================
# 3. 参数匹配
# ==========================================

def check_args(expected, actual):
    """检查预期参数是否全部正确传入"""

    return all(
        actual.get(key) == value
        for key, value in expected.items()
    )


# ==========================================
# 4. 执行单个评测用例
# ==========================================

def run_case(graph, case):

    case_id = case["id"]

    try:
        # 每道题使用独立会话，避免记忆相互污染
        thread_id = f"eval-{case_id}-{uuid.uuid4().hex[:8]}"

        result = graph.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": case["question"]
                    }
                ]
            },
            config={
                "configurable": {
                    "thread_id": thread_id
                },
                "recursion_limit": 20
            }
        )

        actual_calls = extract_tool_calls(result)

        expected_tool = case["expected_tool"]
        expected_args = case["expected_args"]

        if expected_tool is None:

            selection_pass = len(actual_calls) == 0
            parameter_pass = None

        else:

            matching_calls = [
                call for call in actual_calls
                if call["name"] == expected_tool
            ]

            # 严格检查工具选择：只能调用预期工具
            selection_pass = (
                len(actual_calls) == 1
                and len(matching_calls) == 1
            )

            parameter_pass = (
                len(matching_calls) == 1
                and check_args(
                    expected_args,
                    matching_calls[0]["args"]
                )
            )

        return {
            "id": case_id,
            "question": case["question"],
            "expected_tool": expected_tool,
            "actual_tool_calls": actual_calls,
            "selection_pass": selection_pass,
            "parameter_pass": parameter_pass,
            "error": None
        }

    except Exception as exc:

        return {
            "id": case_id,
            "question": case["question"],
            "expected_tool": case["expected_tool"],
            "actual_tool_calls": [],
            "selection_pass": False,
            "parameter_pass": (
                None if case["expected_tool"] is None else False
            ),
            "error": f"{type(exc).__name__}: {exc}"
        }


# ==========================================
# 5. 汇总评测指标
# ==========================================

def calculate_metrics(results):

    total = len(results)

    selection_correct = sum(
        item["selection_pass"] for item in results
    )

    parameter_cases = [
        item for item in results
        if item["expected_tool"] is not None
    ]

    parameter_correct = sum(
        item["parameter_pass"] is True
        for item in parameter_cases
    )

    no_tool_cases = [
        item for item in results
        if item["expected_tool"] is None
    ]

    no_tool_correct = sum(
        item["selection_pass"]
        for item in no_tool_cases
    )

    def percentage(correct, count):
        if count == 0:
            return None
        return round(correct / count * 100, 2)

    return {
        "total_cases": total,

        "tool_selection": {
            "correct": selection_correct,
            "total": total,
            "accuracy": percentage(selection_correct, total)
        },

        "parameter_extraction": {
            "correct": parameter_correct,
            "total": len(parameter_cases),
            "accuracy": percentage(
                parameter_correct,
                len(parameter_cases)
            )
        },

        "no_tool_decision": {
            "correct": no_tool_correct,
            "total": len(no_tool_cases),
            "accuracy": percentage(
                no_tool_correct,
                len(no_tool_cases)
            )
        }
    }


# ==========================================
# 6. 主程序
# ==========================================

def main():

    cases_path = ROOT / "evals" / "eval_cases.json"

    report_path = ROOT / "evals" / "eval_report.json"

    with open(cases_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    print("=" * 60)
    print("GlowTrend Agent 自动化评测 V0.1")
    print("=" * 60)

    print(f"\n评测用例数量：{len(cases)}")

    print("\n正在构建 Agent...")

    graph = build_graph()

    print("Agent 构建成功！")

    results = []

    for index, case in enumerate(cases, start=1):

        print(
            f"\n[{index}/{len(cases)}] "
            f"正在测试 {case['id']}..."
        )

        result = run_case(graph, case)

        results.append(result)

        print(
            "工具选择：",
            "PASS" if result["selection_pass"] else "FAIL"
        )

        if result["parameter_pass"] is not None:
            print(
                "参数提取：",
                "PASS" if result["parameter_pass"] else "FAIL"
            )

        if result["error"]:
            print("错误：", result["error"])

    metrics = calculate_metrics(results)

    report = {
        "project": "GlowTrend",
        "evaluation_version": "V0.1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "metrics": metrics,
        "results": results
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("\n" + "=" * 60)
    print("评测结果汇总")
    print("=" * 60)

    for name, metric in metrics.items():

        if isinstance(metric, dict):
            print(
                f"{name}: "
                f"{metric['correct']}/{metric['total']} "
                f"({metric['accuracy']}%)"
            )

        else:
            print(f"{name}: {metric}")

    print("\n详细报告已保存：")
    print(report_path)

    print("\n评测结束！")


if __name__ == "__main__":
    main()
