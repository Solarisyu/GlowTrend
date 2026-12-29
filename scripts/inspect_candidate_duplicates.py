
from pathlib import Path
from datetime import datetime
import hashlib
import json
import sqlite3
import tempfile

import pandas as pd


# ============================================================
# 1. 项目配置
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DOCS_DIR = ROOT / "docs"

OUTPUT_CSV = PROCESSED_DIR / "candidate_duplicate_reviews.csv"
REPORT_PATH = DOCS_DIR / "duplicate_review_report.md"

CHUNK_SIZE = 50_000

# 与第二轮审计保持一致
IDENTITY_COLUMNS = [
    "author_id",
    "product_id",
    "submission_time",
    "rating",
    "review_text",
]

META_COLUMNS = [
    "_source_file",
    "_source_record_number",
    "_candidate_key",
]


# ============================================================
# 2. 生成候选重复识别键
# ============================================================

def generate_candidate_hashes(chunk):
    """
    使用作者、产品、日期、评分和评论文本生成 SHA-256。
    保持与第二轮审计相同的字段和标准化规则。
    """

    normalized = (
        chunk[IDENTITY_COLUMNS]
        .fillna("")
        .astype(str)
    )

    hashes = []

    for row in normalized.itertuples(
        index=False,
        name=None,
    ):

        content = json.dumps(
            row,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        digest = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

        hashes.append(digest)

    return hashes


# ============================================================
# 3. 获取评论文件
# ============================================================

def get_review_files():

    files = sorted(
        RAW_DIR.glob("reviews_*.csv"),
        key=lambda path: path.name.lower(),
    )

    if not files:
        raise FileNotFoundError(
            f"没有找到评论文件：{RAW_DIR}"
        )

    return files


# ============================================================
# 4. 第一轮扫描：统计重复键
# ============================================================

def collect_duplicate_keys(files, db_path):

    print("\n第一阶段：扫描评论并统计候选重复键")
    print("=" * 55)

    conn = sqlite3.connect(db_path)

    conn.execute("""
        CREATE TABLE candidate_keys (
            key_hash TEXT PRIMARY KEY,
            occurrences INTEGER NOT NULL
        )
    """)

    try:

        for file_path in files:

            print(f"\n正在扫描：{file_path.name}")

            reader = pd.read_csv(
                file_path,
                dtype="string",
                chunksize=CHUNK_SIZE,
                encoding="utf-8-sig",
                encoding_errors="replace",
                on_bad_lines="warn",
            )

            total_rows = 0

            for chunk in reader:

                hashes = generate_candidate_hashes(
                    chunk
                )

                conn.executemany(
                    """
                    INSERT INTO candidate_keys
                    (key_hash, occurrences)
                    VALUES (?, 1)
                    ON CONFLICT(key_hash)
                    DO UPDATE SET
                    occurrences = occurrences + 1
                    """,
                    ((value,) for value in hashes),
                )

                total_rows += len(chunk)

                conn.commit()

                print(
                    f"  已扫描 {total_rows:,} 行",
                    end="\r",
                )

            print(
                f"\n完成：{file_path.name}"
            )

        rows = conn.execute("""
            SELECT key_hash, occurrences
            FROM candidate_keys
            WHERE occurrences > 1
        """).fetchall()

    finally:
        conn.close()

    duplicate_counts = dict(rows)

    duplicate_groups = len(duplicate_counts)

    duplicate_records = sum(
        duplicate_counts.values()
    )

    duplicate_occurrences = sum(
        count - 1
        for count in duplicate_counts.values()
    )

    print("\n候选重复统计完成！")

    print(f"重复组数量：{duplicate_groups:,}")
    print(f"涉及记录数量：{duplicate_records:,}")
    print(f"重复出现次数：{duplicate_occurrences:,}")

    return duplicate_counts


# ============================================================
# 5. 第二轮扫描：导出重复记录
# ============================================================

def export_duplicate_records(files, duplicate_counts):

    print("\n第二阶段：提取候选重复评论")
    print("=" * 55)

    if OUTPUT_CSV.exists():
        OUTPUT_CSV.unlink()

    duplicate_keys = set(
        duplicate_counts.keys()
    )

    first_write = True
    exported_count = 0

    for file_path in files:

        print(f"\n正在提取：{file_path.name}")

        reader = pd.read_csv(
            file_path,
            dtype="string",
            chunksize=CHUNK_SIZE,
            encoding="utf-8-sig",
            encoding_errors="replace",
            on_bad_lines="warn",
        )

        rows_seen = 0

        for chunk in reader:

            hashes = generate_candidate_hashes(
                chunk
            )

            mask = [
                value in duplicate_keys
                for value in hashes
            ]

            if any(mask):

                selected = chunk.loc[mask].copy()

                # 记录来源文件
                selected["_source_file"] = (
                    file_path.name
                )

                # 记录 CSV 数据记录序号
                selected["_source_record_number"] = [
                    rows_seen + index + 1
                    for index, matched in enumerate(mask)
                    if matched
                ]

                # 记录候选重复组 ID
                selected["_candidate_key"] = [
                    value
                    for value, matched in zip(hashes, mask)
                    if matched
                ]

                selected.to_csv(
                    OUTPUT_CSV,
                    mode="w" if first_write else "a",
                    header=first_write,
                    index=False,
                    encoding="utf-8-sig",
                )

                first_write = False

                exported_count += len(selected)

            rows_seen += len(chunk)

        print(f"完成：{file_path.name}")

    print(
        f"\n成功导出 {exported_count:,} 条候选重复记录"
    )

    return exported_count


# ============================================================
# 6. 分析重复组内部字段差异
# ============================================================

def analyze_duplicate_groups():

    print("\n第三阶段：分析重复组字段差异")
    print("=" * 55)

    if not OUTPUT_CSV.exists():

        return pd.DataFrame()

    df = pd.read_csv(
        OUTPUT_CSV,
        dtype="string",
        keep_default_na=False,
    )

    if df.empty:
        return pd.DataFrame()

    original_columns = [
        column
        for column in df.columns
        if column not in META_COLUMNS
    ]

    comparison_columns = [
        column
        for column in original_columns
        if column not in IDENTITY_COLUMNS
    ]

    summaries = []

    grouped = df.groupby(
        "_candidate_key",
        sort=False,
    )

    for key, group in grouped:

        if len(group) < 2:
            continue

        # 找出候选重复组中存在差异的非识别字段
        different_fields = []

        for column in comparison_columns:

            unique_count = group[column].nunique(
                dropna=False
            )

            if unique_count > 1:
                different_fields.append(column)

        # 统计真正完全相同的原始记录
        unique_full_rows = len(
            group[original_columns].drop_duplicates()
        )

        exact_duplicate_count = (
            len(group) - unique_full_rows
        )

        source_files = sorted(
            group["_source_file"].unique().tolist()
        )

        record_locations = []

        for _, row in group.iterrows():

            record_locations.append(
                f"{row['_source_file']}"
                f" 第{row['_source_record_number']}条"
            )

        summaries.append({

            "candidate_key": key[:16],

            "record_count": len(group),

            "extra_occurrences": len(group) - 1,

            "different_fields": (
                ", ".join(different_fields)
                if different_fields
                else "无"
            ),

            "exact_duplicate_count": exact_duplicate_count,

            "source_files": ", ".join(source_files),

            "record_locations": "; ".join(
                record_locations
            ),

        })

    summary_df = pd.DataFrame(summaries)

    if not summary_df.empty:

        summary_df = summary_df.sort_values(
            by="record_count",
            ascending=False,
        )

    print(
        f"分析完成，共发现 {len(summary_df):,} 个重复组"
    )

    return summary_df


# ============================================================
# 7. 生成 Markdown 调查报告
# ============================================================

def generate_report(
    duplicate_counts,
    exported_count,
    summary_df,
):

    DOCS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    duplicate_groups = len(duplicate_counts)

    duplicate_occurrences = sum(
        count - 1
        for count in duplicate_counts.values()
    )

    lines = [

        "# GlowTrend 疑似重复评论调查报告",

        "",

        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",

        "",

        "## 一、总体统计",

        "",

        f"- 候选重复组数量：{duplicate_groups:,}",

        f"- 候选重复记录数量：{exported_count:,}",

        f"- 重复出现次数：{duplicate_occurrences:,}",

        f"- 实际完全重复记录数量：{summary_df['exact_duplicate_count'].sum() if not summary_df.empty else 0:,}",

        "",

        "## 二、重复组字段差异",

        "",

    ]

    if summary_df.empty:

        lines.append(
            "没有发现需要进一步调查的候选重复组。"
        )

    else:

        lines.extend([

            "| 重复组 | 记录数 | 重复出现次数 | 差异字段 |",

            "|---|---:|---:|---|",

        ])

        for _, row in summary_df.iterrows():

            lines.append(

                f"| {row['candidate_key']} "
                f"| {row['record_count']} "
                f"| {row['extra_occurrences']} "
                f"| {row['different_fields']} |"

            )

    lines.extend([

        "",

        "## 三、判断原则",

        "",

        "1. 候选重复组使用 author_id、product_id、submission_time、rating、review_text 识别。",

        "2. 如果其他字段不同，不能直接认定为重复评论。",

        "3. 如果全部原始字段完全相同，属于完全重复记录候选。",

        "4. 当前脚本只识别和导出数据，不自动删除任何评论。",

        "",

        "## 四、人工复核建议",

        "",

        "- 检查不同来源文件中的相同评论。",

        "- 对比 helpfulness 和反馈数量。",

        "- 检查 Unnamed: 0 是否只是导出索引。",

        "- 检查评论文本是否完全一致。",

        "- 在确认业务含义之前，不执行删除。",

        "",

        "## 五、文件位置",

        "",

        f"- 候选记录：{OUTPUT_CSV.relative_to(ROOT)}",

        f"- 调查报告：{REPORT_PATH.relative_to(ROOT)}",

        "",

        "注意：导出的评论包含原始用户评论及相关字段，"
        "请仅用于本地研究，不要未经许可上传至公开 GitHub 仓库。",

    ])

    REPORT_PATH.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print("\n调查报告已生成！")
    print(f"报告位置：{REPORT_PATH}")


# ============================================================
# 8. 主程序
# ============================================================

def main():

    print("=" * 60)
    print("GlowTrend 第三轮：疑似重复评论调查")
    print("=" * 60)

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"找不到原始数据目录：{RAW_DIR}"
        )

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    DOCS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    files = get_review_files()

    # 临时 SQLite 数据库
    with tempfile.TemporaryDirectory() as temp_dir:

        db_path = Path(temp_dir) / "duplicates.sqlite"

        duplicate_counts = collect_duplicate_keys(
            files,
            db_path,
        )

    # 导出候选重复记录
    exported_count = export_duplicate_records(
        files,
        duplicate_counts,
    )

    # 分析重复组
    summary_df = analyze_duplicate_groups()

    # 生成报告
    generate_report(
        duplicate_counts,
        exported_count,
        summary_df,
    )

    print("\n" + "=" * 60)
    print("GlowTrend 第三轮调查完成！")
    print(f"候选记录：{OUTPUT_CSV}")
    print(f"调查报告：{REPORT_PATH}")
    print("=" * 60)


if __name__ == "__main__":
    main()
