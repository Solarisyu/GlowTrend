
from pathlib import Path
from collections import defaultdict
from datetime import datetime

import pandas as pd


# ==============================
# 1. 项目路径配置
# ==============================

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "docs"

REPORT_PATH = REPORT_DIR / "data_quality_report.md"

CHUNK_SIZE = 100_000


# ==============================
# 2. 辅助函数
# ==============================

def find_column(columns, candidates):
    """根据候选名称查找字段。"""
    mapping = {
        str(col).strip().lower(): col
        for col in columns
    }

    for candidate in candidates:
        if candidate in mapping:
            return mapping[candidate]

    return None


def normalize_id(value):
    """统一 ID 格式。"""
    value = str(value).strip()

    if value.endswith(".0"):
        value = value[:-2]

    return value


# ==============================
# 3. 单个 CSV 文件分析
# ==============================

def analyze_file(file_path, product_ids=None):

    print(f"\n正在检查：{file_path.name}")

    result = {
        "name": file_path.name,
        "size_mb": round(file_path.stat().st_size / 1024**2, 2),
        "rows": 0,
        "columns": [],
        "dtypes": {},
        "missing": defaultdict(int),
        "chunk_duplicates": 0,
        "product_id_total": 0,
        "product_id_matched": 0,
        "error": None,
    }

    seen_product_ids = set()

    try:
        reader = pd.read_csv(
            file_path,
            chunksize=CHUNK_SIZE,
            encoding="utf-8-sig",
            encoding_errors="replace",
            on_bad_lines="warn",
        )

        for index, chunk in enumerate(reader):

            result["rows"] += len(chunk)

            # 第一批数据记录字段和类型
            if index == 0:
                result["columns"] = list(chunk.columns)

                result["dtypes"] = {
                    col: str(dtype)
                    for col, dtype in chunk.dtypes.items()
                }

            # 缺失值统计
            missing = chunk.isna().sum()

            for col, count in missing.items():
                result["missing"][col] += int(count)

            # 当前数据块内部的重复行
            result["chunk_duplicates"] += int(
                chunk.duplicated().sum()
            )

            # 产品 ID 统计
            product_col = find_column(
                chunk.columns,
                ["product_id", "productid"]
            )

            if product_col is not None:

                ids = (
                    chunk[product_col]
                    .dropna()
                    .map(normalize_id)
                )

                if "product_info" in file_path.name.lower():

                    for product_id in ids:
                        if product_id in seen_product_ids:
                            continue

                        seen_product_ids.add(product_id)

                elif product_ids is not None:

                    result["product_id_total"] += len(ids)

                    result["product_id_matched"] += sum(
                        product_id in product_ids
                        for product_id in ids
                    )

            print(
                f"  已处理 {result['rows']:,} 行",
                end="\r"
            )

    except Exception as exc:
        result["error"] = str(exc)

    print(f"\n完成：{file_path.name}")

    return result, seen_product_ids


# ==============================
# 4. 扫描所有 CSV
# ==============================

def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(
        RAW_DIR.glob("*.csv"),
        key=lambda p: (
            0 if "product_info" in p.name.lower() else 1,
            p.name.lower()
        )
    )

    if not files:
        print("错误：没有找到 CSV 文件！")
        return

    print("=" * 50)
    print("GlowTrend 数据质量检查")
    print("=" * 50)

    results = []
    product_ids = set()

    for file_path in files:

        result, found_ids = analyze_file(
            file_path,
            product_ids if product_ids else None
        )

        results.append(result)

        if "product_info" in file_path.name.lower():
            product_ids = found_ids

    # ==============================
    # 5. 生成 Markdown 报告
    # ==============================

    report = [
        "# GlowTrend 数据质量检查报告",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        f"检查文件数量：{len(results)}",
        "",
    ]

    for result in results:

        report.extend([
            f"## {result['name']}",
            "",
            f"- 文件大小：{result['size_mb']} MB",
            f"- 数据行数：{result['rows']:,}",
            f"- 字段数量：{len(result['columns'])}",
            "",
        ])

        if result["error"]:
            report.extend([
                f"- 读取错误：{result['error']}",
                ""
            ])
            continue

        report.extend([
            "### 字段与数据类型",
            "",
            "| 字段 | 数据类型 | 缺失数量 | 缺失比例 |",
            "|---|---|---:|---:|",
        ])

        for col in result["columns"]:

            missing = result["missing"][col]

            ratio = (
                missing / result["rows"] * 100
                if result["rows"] else 0
            )

            report.append(
                f"| {col} | {result['dtypes'].get(col, '未知')} "
                f"| {missing:,} | {ratio:.2f}% |"
            )

        report.extend([
            "",
            "### 重复记录检查",
            "",
            f"- 数据块内部重复行数：{result['chunk_duplicates']:,}",
            "- 注意：尚未检测跨数据块重复行。",
            "",
        ])

        if result["product_id_total"] > 0:

            total = result["product_id_total"]
            matched = result["product_id_matched"]

            rate = matched / total * 100

            report.extend([
                "### 产品 ID 关联检查",
                "",
                f"- 评论产品 ID 数量：{total:,}",
                f"- 匹配产品 ID 数量：{matched:,}",
                f"- 匹配率：{rate:.2f}%",
                "",
            ])

    report.extend([
        "---",
        "",
        "注：字段类型取自首批数据；重复行统计仅覆盖各数据块内部，"
        "不代表全文件全局去重结果。",
    ])

    REPORT_PATH.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n" + "=" * 50)
    print("数据质量检查完成！")
    print(f"报告位置：{REPORT_PATH}")
    print("=" * 50)


if __name__ == "__main__":
    main()
