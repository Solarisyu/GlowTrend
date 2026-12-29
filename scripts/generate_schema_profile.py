
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DOCS_DIR = ROOT / "docs"

CHUNK_SIZE = 50000

SENSITIVE_COLUMNS = {
    "author_id",
    "review_text",
    "review_title",
}

def inspect_files(files, title):

    stats = {}
    total_rows = 0

    for file_path in files:

        print(f"正在分析：{file_path.name}")

        for chunk in pd.read_csv(
            file_path,
            dtype="string",
            chunksize=CHUNK_SIZE,
            encoding="utf-8-sig",
            encoding_errors="replace",
            on_bad_lines="warn",
        ):

            total_rows += len(chunk)

            for col in chunk.columns:

                if col not in stats:
                    stats[col] = {
                        "missing": 0,
                        "blank": 0,
                        "samples": set(),
                    }

                series = chunk[col]

                blank = (
                    series.notna()
                    & series.str.strip().eq("")
                )

                missing = series.isna() | blank

                stats[col]["missing"] += int(
                    missing.sum()
                )

                stats[col]["blank"] += int(
                    blank.sum()
                )

                if col not in SENSITIVE_COLUMNS:

                    values = series[~missing]

                    for value in values.head(100):

                        value = str(value).strip()

                        if len(value) > 70:
                            value = value[:70] + "..."

                        if len(stats[col]["samples"]) < 3:
                            stats[col]["samples"].add(value)

        print(f"完成：{file_path.name}")

    return title, total_rows, stats


def write_report(results):

    DOCS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    lines = [
        "# GlowTrend 数据结构画像",
        "",
        "本报告用于数据库设计前的字段确认。",
        "",
    ]

    for title, total_rows, stats in results:

        lines.extend([
            f"## {title}",
            "",
            f"- 总记录数：{total_rows:,}",
            f"- 字段数量：{len(stats)}",
            "",
            "| 字段 | 缺失数量 | 缺失比例 | 示例值 |",
            "|---|---:|---:|---|",
        ])

        for col, info in stats.items():

            missing = info["missing"]

            rate = (
                missing / total_rows * 100
                if total_rows else 0
            )

            samples = (
                "；".join(sorted(info["samples"]))
                if info["samples"]
                else "不展示文本或用户标识"
            )

            lines.append(
                f"| {col} | {missing:,} | "
                f"{rate:.2f}% | {samples} |"
            )

        lines.append("")

    lines.extend([
        "## 数据库设计注意事项",
        "",
        "- 原始 CSV 不直接修改。",
        "- product_id 应作为产品关联键候选。",
        "- author_id 不作为公开展示的用户标识。",
        "- Unnamed: 0 暂不作为业务主键。",
        "- 缺失值在数据库中原则上保留为 NULL。",
        "- 字段最终类型需要结合业务含义确认。",
    ])

    output = DOCS_DIR / "schema_profile.md"

    output.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print("\n数据结构画像生成成功！")
    print(f"报告位置：{output}")


def main():

    print("=" * 55)
    print("GlowTrend 数据结构画像生成")
    print("=" * 55)

    product_file = RAW_DIR / "product_info.csv"

    review_files = sorted(
        RAW_DIR.glob("reviews_*.csv")
    )

    if not product_file.exists():
        raise FileNotFoundError(product_file)

    if not review_files:
        raise FileNotFoundError("没有找到评论 CSV")

    product_result = inspect_files(
        [product_file],
        "产品数据",
    )

    review_result = inspect_files(
        review_files,
        "评论数据（合并五个文件统计）",
    )

    write_report([
        product_result,
        review_result,
    ])


if __name__ == "__main__":
    main()
