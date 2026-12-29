
from pathlib import Path
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import sqlite3
import tempfile

import pandas as pd


# ============================================================
# 1. 项目路径与运行配置
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "docs"
REPORT_PATH = REPORT_DIR / "data_validation_report.md"

# 每次只读取 50,000 行，避免一次性加载全部评论
CHUNK_SIZE = 50_000


# ============================================================
# 2. 通用辅助函数
# ============================================================

def get_number(series):
    """将字段转换为数值；无法转换的内容记为 NaN。"""
    return pd.to_numeric(series, errors="coerce")


def update_range(ranges, name, series):
    """累计数值字段的全局最小值和最大值。"""
    values = get_number(series).dropna()

    if values.empty:
        return

    minimum = float(values.min())
    maximum = float(values.max())

    if name not in ranges:
        ranges[name] = [minimum, maximum]
    else:
        ranges[name][0] = min(ranges[name][0], minimum)
        ranges[name][1] = max(ranges[name][1], maximum)


def generate_hashes(dataframe):
    """
    为每行生成 SHA-256 哈希。
    先将缺失值统一为空字符串，再按字段顺序序列化。
    """
    normalized = dataframe.fillna("").astype("string")
    hashes = []

    for row in normalized.itertuples(index=False, name=None):
        content = json.dumps(
            tuple(str(value) for value in row),
            ensure_ascii=False,
            separators=(",", ":"),
        )

        digest = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

        hashes.append(digest)

    return hashes


def insert_unique(conn, table_name, values):
    """
    将值写入 SQLite 唯一键表。
    返回此前已经出现过的值的数量。
    """
    if not values:
        return 0

    before = conn.total_changes

    conn.executemany(
        f"INSERT OR IGNORE INTO {table_name}(value) VALUES (?)",
        ((str(value),) for value in values),
    )

    inserted = conn.total_changes - before

    return len(values) - inserted


def write_section(lines, title, stats, ranges=None):
    """将统计结果写入 Markdown 报告。"""

    lines.extend([
        f"## {title}",
        ""
    ])

    for key, value in stats.items():
        if isinstance(value, int):
            lines.append(f"- {key}：{value:,}")
        else:
            lines.append(f"- {key}：{value}")

    if ranges:
        lines.extend([
            "",
            "### 数值范围及日期范围",
            ""
        ])

        for name, values in ranges.items():

            # 数值范围
            if all(
                isinstance(value, (int, float))
                for value in values
            ):
                lines.append(
                    f"- {name}：{values[0]:.4f} ~ {values[1]:.4f}"
                )

            # 日期范围
            else:
                lines.append(
                    f"- {name}：{values[0]} ~ {values[1]}"
                )

    lines.append("")


# ============================================================
# 3. 产品数据审计
# ============================================================

def audit_products():

    file_path = RAW_DIR / "product_info.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"找不到产品数据文件：{file_path}"
        )

    print("\n开始审计产品数据...")

    stats = defaultdict(int)
    ranges = {}
    product_ids = set()

    reader = pd.read_csv(
        file_path,
        dtype="string",
        chunksize=CHUNK_SIZE,
        encoding="utf-8-sig",
        encoding_errors="replace",
        on_bad_lines="warn",
    )

    for chunk in reader:

        stats["总记录数"] += len(chunk)

        # 产品 ID 检查
        ids = chunk["product_id"].dropna().str.strip()
        ids = ids[ids.ne("")]

        stats["产品ID有效记录数"] += len(ids)

        for product_id in ids:

            if product_id in product_ids:
                stats["重复产品ID数量"] += 1
            else:
                product_ids.add(product_id)

        # 产品评分检查
        rating = get_number(chunk["rating"])

        stats["产品评分缺失数量"] += int(
            rating.isna().sum()
        )

        stats["产品评分越界数量"] += int(
            (
                rating.notna()
                & ~rating.between(1, 5)
            ).sum()
        )

        # 产品评论数量检查
        review_count = get_number(chunk["reviews"])

        stats["产品评论数为负数量"] += int(
            (review_count < 0).sum()
        )

        # 产品价格检查
        price = get_number(chunk["price_usd"])

        stats["产品负价格数量"] += int(
            (price < 0).sum()
        )

        stats["产品零价格数量"] += int(
            (price == 0).sum()
        )

        update_range(ranges, "产品价格", price)
        update_range(ranges, "产品评分", rating)

        # 布尔字段检查
        boolean_columns = [
            "limited_edition",
            "new",
            "online_only",
            "out_of_stock",
            "sephora_exclusive",
        ]

        for column in boolean_columns:

            values = get_number(chunk[column])

            invalid = (
                values.notna()
                & ~values.isin([0, 1])
            )

            stats[f"{column} 非0/1数量"] += int(
                invalid.sum()
            )

    stats["唯一产品ID数量"] = len(product_ids)

    print("产品数据审计完成！")

    return stats, ranges, product_ids


# ============================================================
# 4. 评论数据审计
# ============================================================

def audit_reviews(product_ids, conn):

    files = sorted(
        RAW_DIR.glob("reviews_*.csv")
    )

    if not files:
        raise FileNotFoundError(
            "没有找到评论 CSV 文件"
        )

    stats = defaultdict(int)
    ranges = {}

    # 日期使用 Timestamp 保存
    date_min = None
    date_max = None

    # 候选重复评论识别字段
    identity_columns = [
        "author_id",
        "product_id",
        "submission_time",
        "rating",
        "review_text",
    ]

    for file_path in files:

        print(f"\n正在审计：{file_path.name}")

        reader = pd.read_csv(
            file_path,
            dtype="string",
            chunksize=CHUNK_SIZE,
            encoding="utf-8-sig",
            encoding_errors="replace",
            on_bad_lines="warn",
        )

        for chunk in reader:

            stats["评论总记录数"] += len(chunk)

            # ------------------------------------------------
            # 1. 评分检查
            # ------------------------------------------------

            rating = get_number(chunk["rating"])

            stats["评分缺失数量"] += int(
                rating.isna().sum()
            )

            stats["评分越界数量"] += int(
                (
                    rating.notna()
                    & ~rating.between(1, 5)
                ).sum()
            )

            update_range(
                ranges,
                "评论评分",
                rating
            )

            # ------------------------------------------------
            # 2. 推荐字段检查
            # ------------------------------------------------

            recommended = get_number(
                chunk["is_recommended"]
            )

            stats["推荐字段缺失数量"] += int(
                recommended.isna().sum()
            )

            stats["推荐字段非法值数量"] += int(
                (
                    recommended.notna()
                    & ~recommended.isin([0, 1])
                ).sum()
            )

            # ------------------------------------------------
            # 3. Helpfulness 检查
            # ------------------------------------------------

            helpfulness = get_number(
                chunk["helpfulness"]
            )

            stats["Helpfulness越界数量"] += int(
                (
                    helpfulness.notna()
                    & ~helpfulness.between(0, 1)
                ).sum()
            )

            update_range(
                ranges,
                "Helpfulness",
                helpfulness
            )

            # ------------------------------------------------
            # 4. 反馈数量检查
            # ------------------------------------------------

            total = get_number(
                chunk["total_feedback_count"]
            )

            positive = get_number(
                chunk["total_pos_feedback_count"]
            )

            negative = get_number(
                chunk["total_neg_feedback_count"]
            )

            stats["反馈数量负数记录"] += int(
                (
                    (total < 0)
                    | (positive < 0)
                    | (negative < 0)
                ).sum()
            )

            valid_feedback = (
                total.notna()
                & positive.notna()
                & negative.notna()
            )

            mismatch = valid_feedback & (
                total != positive + negative
            )

            stats["正负反馈合计不一致数量"] += int(
                mismatch.sum()
            )

            # ------------------------------------------------
            # 5. 日期检查
            # ------------------------------------------------

            dates = pd.to_datetime(
                chunk["submission_time"],
                errors="coerce",
                utc=True,
                format="mixed",
            )

            stats["日期解析失败数量"] += int(
                dates.isna().sum()
            )

            valid_dates = dates.dropna()

            if not valid_dates.empty:

                current_min = valid_dates.min()
                current_max = valid_dates.max()

                if (
                    date_min is None
                    or current_min < date_min
                ):
                    date_min = current_min

                if (
                    date_max is None
                    or current_max > date_max
                ):
                    date_max = current_max

            # ------------------------------------------------
            # 6. 评论价格检查
            # ------------------------------------------------

            price = get_number(
                chunk["price_usd"]
            )

            stats["评论负价格数量"] += int(
                (price < 0).sum()
            )

            stats["评论零价格数量"] += int(
                (price == 0).sum()
            )

            update_range(
                ranges,
                "评论价格",
                price
            )

            # ------------------------------------------------
            # 7. 评论文本检查
            # ------------------------------------------------

            review_text = chunk["review_text"]

            stats["评论文本缺失数量"] += int(
                review_text.isna().sum()
            )

            stats["评论文本纯空白数量"] += int(
                (
                    review_text.notna()
                    & review_text.str.strip().eq("")
                ).sum()
            )

            # ------------------------------------------------
            # 8. 产品 ID 关联检查
            # ------------------------------------------------

            ids = (
                chunk["product_id"]
                .dropna()
                .str.strip()
            )

            ids = ids[ids.ne("")]

            stats["有效评论产品ID数量"] += len(ids)

            matched_mask = ids.isin(product_ids)

            stats["匹配产品ID数量"] += int(
                matched_mask.sum()
            )

            stats["未匹配产品ID数量"] += int(
                (~matched_mask).sum()
            )

            # ------------------------------------------------
            # 9. Unnamed: 0 检查
            # ------------------------------------------------

            if "Unnamed: 0" in chunk.columns:

                indexes = (
                    chunk["Unnamed: 0"]
                    .dropna()
                    .str.strip()
                )

                indexes = indexes[indexes.ne("")]

                stats["重复Unnamed索引值出现次数"] += (
                    insert_unique(
                        conn,
                        "review_indexes",
                        indexes.tolist(),
                    )
                )

            # ------------------------------------------------
            # 10. 全局完整行重复检查
            # ------------------------------------------------

            row_hashes = generate_hashes(chunk)

            stats["完整重复行数量"] += insert_unique(
                conn,
                "full_rows",
                row_hashes,
            )

            # ------------------------------------------------
            # 11. 候选重复评论检查
            # ------------------------------------------------

            available_columns = [
                column
                for column in identity_columns
                if column in chunk.columns
            ]

            if len(available_columns) == len(identity_columns):

                candidate_hashes = generate_hashes(
                    chunk[identity_columns]
                )

                stats["候选重复评论数量"] += insert_unique(
                    conn,
                    "candidate_reviews",
                    candidate_hashes,
                )

        print(f"完成：{file_path.name}")

    # 日期范围写入 ranges
    if date_min is not None and date_max is not None:

        ranges["评论日期范围"] = [
            date_min.strftime("%Y-%m-%d"),
            date_max.strftime("%Y-%m-%d"),
        ]

    return stats, ranges


# ============================================================
# 5. 主程序
# ============================================================

def main():

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"找不到原始数据目录：{RAW_DIR}"
        )

    print("=" * 55)
    print("GlowTrend 第二轮数据审计")
    print("=" * 55)

    # 产品数据审计
    product_stats, product_ranges, product_ids = (
        audit_products()
    )

    # 使用临时 SQLite 数据库检查跨文件、跨数据块重复值
    with tempfile.TemporaryDirectory() as temp_dir:

        db_path = Path(temp_dir) / "audit.sqlite"

        conn = sqlite3.connect(db_path)

        try:

            conn.execute(
                "CREATE TABLE review_indexes (value TEXT PRIMARY KEY)"
            )

            conn.execute(
                "CREATE TABLE full_rows (value TEXT PRIMARY KEY)"
            )

            conn.execute(
                "CREATE TABLE candidate_reviews (value TEXT PRIMARY KEY)"
            )

            review_stats, review_ranges = audit_reviews(
                product_ids,
                conn
            )

            conn.commit()

        finally:
            conn.close()

    # ========================================================
    # 6. 生成 Markdown 报告
    # ========================================================

    lines = [
        "# GlowTrend 第二轮数据审计报告",
        "",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "本报告用于检查数据完整性、数值有效性、ID 关联和跨文件重复情况。",
        "",
    ]

    write_section(
        lines,
        "产品数据审计",
        product_stats,
        product_ranges,
    )

    write_section(
        lines,
        "评论数据审计",
        review_stats,
        review_ranges,
    )

    total_ids = review_stats["有效评论产品ID数量"]

    matched_ids = review_stats["匹配产品ID数量"]

    match_rate = (
        matched_ids / total_ids * 100
        if total_ids else 0
    )

    lines.extend([
        "## 综合结果",
        "",
        f"- 产品 ID 关联匹配率：{match_rate:.2f}%",
        f"- 完整重复行数量：{review_stats['完整重复行数量']:,}",
        f"- 候选重复评论数量：{review_stats['候选重复评论数量']:,}",
        (
            "- 重复Unnamed索引值出现次数："
            f"{review_stats['重复Unnamed索引值出现次数']:,}"
        ),
        "",
        (
            "注意：候选重复评论使用作者、产品、日期、评分和评论文本"
            "构成识别键，仅代表需要人工复核，不等于确认重复。"
        ),
        "",
        "完整重复行使用标准化字段后的 SHA-256 哈希识别。",
        "",
        (
            "Helpfulness 暂按 0～1 比例进行范围检查，"
            "最终应结合数据集字段定义确认。"
        ),
        "",
        (
            "Unnamed: 0 疑似 CSV 导出索引；重复索引值不等于"
            "重复评论，也不应作为评论主键。"
        ),
        "",
        "本报告中的异常数量是待调查项，不应直接视为数据错误。",
    ])

    REPORT_PATH.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("\n" + "=" * 55)
    print("第二轮数据审计完成！")
    print(f"报告位置：{REPORT_PATH}")
    print("=" * 55)


if __name__ == "__main__":
    main()
