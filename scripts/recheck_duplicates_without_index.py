
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data" / "processed" / "candidate_duplicate_reviews.csv"
OUTPUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"

META_COLUMNS = [
    "_source_file",
    "_source_record_number",
    "_candidate_key",
]

INDEX_COLUMN = "Unnamed: 0"

METRIC_COLUMNS = {
    "helpfulness",
    "total_feedback_count",
    "total_neg_feedback_count",
    "total_pos_feedback_count",
}


def main():

    print("GlowTrend 第四轮：重复数据分类复核")
    print("=" * 55)

    df = pd.read_csv(
        SOURCE,
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig",
    )

    if "_candidate_key" not in df.columns:
        raise ValueError("缺少候选重复组标识")

    # 排除程序生成的辅助字段和疑似导出索引
    ignored = set(META_COLUMNS)
    ignored.add(INDEX_COLUMN)

    compare_columns = [
        col for col in df.columns
        if col not in ignored
    ]

    if not compare_columns:
        raise ValueError("没有可用于比较的字段")

    summaries = []
    exact_keys = []

    for key, group in df.groupby(
        "_candidate_key",
        sort=False,
    ):

        differences = [
            col
            for col in compare_columns
            if group[col].nunique(dropna=False) > 1
        ]

        if not differences:

            category = "除索引外完全一致"
            exact_keys.append(key)

        elif set(differences).issubset(
            METRIC_COLUMNS
        ):

            category = "仅反馈指标不同"

        else:

            category = "其他业务字段不同，需复核"

        summaries.append({

            "candidate_key": key,

            "record_count": len(group),

            "extra_occurrences": len(group) - 1,

            "category": category,

            "different_fields": (
                ", ".join(differences)
                if differences
                else "无"
            ),

            "source_files": ", ".join(
                sorted(group["_source_file"].unique())
            ),

        })

    result = pd.DataFrame(summaries)

    result.to_csv(
        OUTPUT / "duplicate_group_reclassification.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # 单独导出排除索引后完全一致的记录
    exact_rows = df[
        df["_candidate_key"].isin(exact_keys)
    ].copy()

    exact_rows.to_csv(
        OUTPUT / "semantic_exact_duplicate_candidates.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # 分类统计
    counts = result["category"].value_counts()

    print("\n分类结果")
    print("-" * 55)

    for category in [
        "除索引外完全一致",
        "仅反馈指标不同",
        "其他业务字段不同，需复核",
    ]:

        print(
            f"{category}："
            f"{counts.get(category, 0)} 组"
        )

    print("\n涉及记录总数：", len(df))

    print(
        "排除索引后完全一致的记录：",
        len(exact_rows)
    )

    print("\n生成文件：")
    print(
        OUTPUT / "duplicate_group_reclassification.csv"
    )
    print(
        OUTPUT / "semantic_exact_duplicate_candidates.csv"
    )

    print("\n复核完成！没有删除或修改任何原始数据。")


if __name__ == "__main__":
    main()
