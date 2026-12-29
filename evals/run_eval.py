import argparse
import csv
import json
import sys
import uuid

from collections import defaultdict
from datetime import datetime
from pathlib import Path


# ==========================================
# 1. 项目配置
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from app.graph_agent import build_graph


# ==========================================
# 2. 通用辅助函数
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


def percentage(correct, total):
    if total == 0:
        return None

    return round(correct / total * 100, 2)


# ==========================================
# 3. 提取 Agent 实际工具调用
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
                or "<unknown>"
            )

            raw_args = get_value(call, "args")

            if raw_args is None:
                raw_args = get_value(
                    function,
                    "arguments"
                )

            actual_calls.append({
                "name": name,
                "args": normalize_args(raw_args)
            })

    return actual_calls


# ==========================================
# 4. 严格参数匹配
# ==========================================

def compare_args(expected, actual):

    missing = {
        key: value
        for key, value in expected.items()
        if key not in actual
    }

    mismatched = {
        key: {
            "expected": value,
            "actual": actual.get(key)
        }
        for key, value in expected.items()
        if key in actual and actual[key] != value
    }

    unexpected = {
        key: value
        for key, value in actual.items()
        if key not in expected
    }

    passed = (
        not missing
        and not mismatched
        and not unexpected
    )

    return {
        "passed": passed,
        "missing": missing,
        "mismatched": mismatched,
        "unexpected": unexpected
    }


# ==========================================
# 5. 执行单个评测用例
# ==========================================

def run_case(graph, case):

    case_id = case["id"]

    expected_tool = case["expected_tool"]
    expected_args = case.get("expected_args") or {}

    try:

        thread_id = (
            f"eval-{case_id}-{uuid.uuid4().hex[:8]}"
        )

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

        failure_reasons = []

        argument_check = None

        # 不需要工具的情况
        if expected_tool is None:

            selection_pass = len(actual_calls) == 0

            parameter_pass = None

            if not selection_pass:
                failure_reasons.append(
                    "普通问题错误调用了数据库工具"
                )

        else:

            # 必须且只能调用一个正确工具
            selection_pass = (
                len(actual_calls) == 1
                and actual_calls[0]["name"] == expected_tool
            )

            matching_calls = [
                call
                for call in actual_calls
                if call["name"] == expected_tool
            ]

            if not selection_pass:
                failure_reasons.append(
                    "工具选择错误或存在冗余工具调用"
                )

            if len(actual_calls) == 1 and len(matching_calls) == 1:

                argument_check = compare_args(
                    expected_args,
                    matching_calls[0]["args"]
                )

                parameter_pass = argument_check["passed"]

            else:

                parameter_pass = False

            if not parameter_pass:
                failure_reasons.append(
                    "工具参数不匹配"
                )

        case_pass = (
            selection_pass
            and (
                parameter_pass is None
                or parameter_pass
            )
        )

        return {
            "id": case_id,
            "category": case.get("category", "uncategorized"),
            "question": case["question"],
            "expected_tool": expected_tool,
            "expected_args": expected_args,
            "actual_tool_calls": actual_calls,
            "selection_pass": selection_pass,
            "parameter_pass": parameter_pass,
            "argument_check": argument_check,
            "case_pass": case_pass,
            "failure_reasons": failure_reasons,
            "error": None
        }

    except Exception as exc:

        return {
            "id": case_id,
            "category": case.get("category", "uncategorized"),
            "question": case["question"],
            "expected_tool": expected_tool,
            "expected_args": expected_args,
            "actual_tool_calls": [],
            "selection_pass": False,
            "parameter_pass": (
                None if expected_tool is None else False
            ),
            "argument_check": None,
            "case_pass": False,
            "failure_reasons": ["执行过程中发生异常"],
            "error": f"{type(exc).__name__}: {exc}"
        }


# ==========================================
# 6. 汇总评测指标
# ==========================================

def calculate_metrics(results):

    total = len(results)

    passed = sum(
        item["case_pass"]
        for item in results
    )

    selection_correct = sum(
        item["selection_pass"]
        for item in results
    )

    tool_cases = [
        item for item in results
        if item["expected_tool"] is not None
    ]

    parameter_correct = sum(
        item["parameter_pass"] is True
        for item in tool_cases
    )

    no_tool_cases = [
        item for item in results
        if item["expected_tool"] is None
    ]

    no_tool_correct = sum(
        item["selection_pass"]
        for item in no_tool_cases
    )

    redundant_calls = sum(
        len(item["actual_tool_calls"]) > 1
        for item in results
    )

    # 分类统计
    categories = defaultdict(list)

    for item in results:
        categories[item["category"]].append(item)

    category_metrics = {}

    for name, items in sorted(categories.items()):

        category_metrics[name] = {
            "total": len(items),
            "passed": sum(
                item["case_pass"] for item in items
            ),
            "accuracy": percentage(
                sum(item["case_pass"] for item in items),
                len(items)
            )
        }

    return {

        "overall": {
            "passed": passed,
            "total": total,
            "accuracy": percentage(passed, total)
        },

        "tool_selection": {
            "correct": selection_correct,
            "total": total,
            "accuracy": percentage(
                selection_correct, total
            )
        },

        "parameter_extraction": {
            "correct": parameter_correct,
            "total": len(tool_cases),
            "accuracy": percentage(
                parameter_correct, len(tool_cases)
            )
        },

        "no_tool_decision": {
            "correct": no_tool_correct,
            "total": len(no_tool_cases),
            "accuracy": percentage(
                no_tool_correct, len(no_tool_cases)
            )
        },

        "redundant_tool_calls": {
            "count": redundant_calls,
            "total": total
        },

        "by_category": category_metrics
    }


# ==========================================
# 7. 保存评测报告
# ==========================================

def save_reports(report, report_path):

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=4,
            default=str
        )

    csv_path = report_path.with_suffix(".csv")

    with open(
        csv_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        fields = [
            "id",
            "category",
            "expected_tool",
            "actual_tools",
            "selection_pass",
            "parameter_pass",
            "case_pass",
            "failure_reasons",
            "error"
        ]

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()

        for item in report["results"]:

            writer.writerow({

                "id": item["id"],

                "category": item["category"],

                "expected_tool": item["expected_tool"],

                "actual_tools": " | ".join(
                    call["name"]
                    for call in item["actual_tool_calls"]
                ),

                "selection_pass": item["selection_pass"],

                "parameter_pass": item["parameter_pass"],

                "case_pass": item["case_pass"],

                "failure_reasons": " | ".join(
                    item["failure_reasons"]
                ),

                "error": item["error"]
            })

    return csv_path


# ==========================================
# 8. 主程序
# ==========================================

def main(argv=None):

    parser = argparse.ArgumentParser(
        description="GlowTrend Agent 自动化评测 V0.2"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="限制评测用例数量"
    )

    parser.add_argument(
        "--ids",
        type=str,
        default=None,
        help="指定评测用例，例如 E001,E003"
    )

    parser.add_argument(
        "--output",
        type=str,
        default="evals/eval_report.json",
        help="评测报告保存路径"
    )

    args = parser.parse_args(argv)

    if args.limit is not None and args.limit < 1:
        parser.error("--limit 必须大于0")

    cases_path = ROOT / "evals" / "eval_cases.json"

    with open(
        cases_path,
        "r",
        encoding="utf-8-sig"
    ) as f:

        cases = json.load(f)

    if args.ids:

        selected_ids = {
            item.strip()
            for item in args.ids.split(",")
            if item.strip()
        }

        cases = [
            case for case in cases
            if case["id"] in selected_ids
        ]

        if not cases:
            parser.error("没有找到指定的评测用例")

    if args.limit is not None:
        cases = cases[:args.limit]

    print("=" * 60)
    print("GlowTrend Agent 自动化评测 V0.2")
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
                "参数匹配：",
                "PASS" if result["parameter_pass"] else "FAIL"
            )

        print(
            "用例结果：",
            "PASS" if result["case_pass"] else "FAIL"
        )

        if result["failure_reasons"]:
            print("失败原因：", result["failure_reasons"])

        if result["error"]:
            print("异常：", result["error"])

    metrics = calculate_metrics(results)

    report = {

        "project": "GlowTrend",

        "evaluation_version": "V0.2",

        "generated_at": datetime.now().astimezone().isoformat(),

        "metrics": metrics,

        "results": results
    }

    report_path = Path(args.output)

    if not report_path.is_absolute():
        report_path = ROOT / report_path

    csv_path = save_reports(
        report,
        report_path
    )

    print("\n" + "=" * 60)
    print("评测结果汇总")
    print("=" * 60)

    for name in [
        "overall",
        "tool_selection",
        "parameter_extraction",
        "no_tool_decision"
    ]:

        metric = metrics[name]

        print(
            f"{name}: "
            f"{metric['correct'] if 'correct' in metric else metric['passed']}"
            f"/{metric['total']} "
            f"({metric['accuracy']}%)"
        )

    print(
        "\n冗余工具调用次数：",
        metrics["redundant_tool_calls"]["count"]
    )

    print("\n分类评测结果：")

    for name, metric in metrics["by_category"].items():

        print(
            f"{name}: "
            f"{metric['passed']}/{metric['total']} "
            f"({metric['accuracy']}%)"
        )

    print("\nJSON 报告：", report_path)
    print("CSV 报告：", csv_path)

    print("\n评测结束！")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())