
from pathlib import Path
from collections import Counter
from datetime import datetime

import pandas as pd


# =====================================================
# 1. 项目配置
# =====================================================

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
DOCS_DIR = ROOT / "docs"
PROCESSED_DIR = ROOT / "data" / "processed"

PRODUCT_FILE = RAW_DIR / "product_info.csv"

CHUNK_SIZE = 50000
MAX_SAMPLES = 200

REPORT_FILE = DOCS_DIR / "relation_validation_report.md"
SAMPLE_FILE = PROCESSED_DIR / "relation_mismatch_samples.csv"


def clean(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def number(value):
    try:
        if pd.isna(value) or str(value).strip() == "":
            return None
        return float(value)
    except (ValueError, TypeError):
        return None


# =====================================================
# 2. 读取产品数据
# =====================================================

def load_products():

    print("\n第一阶段：读取产品数据")
    print("=" * 55)

    products = pd.read_csv(
        PRODUCT_FILE,
        dtype="string",
        encoding="utf-8-sig",
    )

    required = {
        "product_id",
        "product_name",
        "brand_id",
        "brand_name",
        "price_usd",
        "reviews",
    }

    missing = required - set(products.columns)

    if missing:
        raise ValueError(f"产品数据缺少字段：{missing}")

    products["product_id"] = (
        products["product_id"].fillna("").str.strip()
    )

    duplicate_ids = int(
        products["product_id"].duplicated(keep=False).sum()
    )

    products = products[
        products["product_id"] != ""
    ].copy()

    print(f"产品记录数：{len(products):,}")
    print(f"重复产品ID涉及记录数：{duplicate_ids:,}")

    return products, duplicate_ids


# =====================================================
# 3. 品牌关系检查
# =====================================================

def validate_brands(products):

    print("\n第二阶段：检查品牌映射")
    print("=" * 55)

    data = products.copy()

    data["brand_id_clean"] = (
        data["brand_id"].fillna("").str.strip()
    )

    data["brand_name_clean"] = (
        data["brand_name"].fillna("").str.strip()
    )

    valid = data[
        (data["brand_id_clean"] != "")
        & (data["brand_name_clean"] != "")
    ]

    # 一个 brand_id 对应多个品牌名称
    id_to_name = (
        valid.groupby("brand_id_clean")[
            "brand_name_clean"
        ].nunique()
    )

    id_conflicts = id_to_name[id_to_name > 1]

    # 一个品牌名称对应多个 brand_id
    name_to_id = (
        valid.groupby("brand_name_clean")[
            "brand_id_clean"
        ].nunique()
    )

    name_conflicts = name_to_id[name_to_id > 1]

    print(f"品牌ID数量：{valid['brand_id_clean'].nunique():,}")
    print(f"品牌名称数量：{valid['brand_name_clean'].nunique():,}")
    print(f"ID对应多个名称的数量：{len(id_conflicts):,}")
    print(f"名称对应多个ID的数量：{len(name_conflicts):,}")

    return {
        "brand_id_count": valid["brand_id_clean"].nunique(),
        "brand_name_count": valid["brand_name_clean"].nunique(),
        "brand_id_conflicts": len(id_conflicts),
        "brand_name_conflicts": len(name_conflicts),
    }


# =====================================================
# 4. 建立产品查询字典
# =====================================================

def build_product_lookup(products):

    data = products.drop_duplicates(
        subset=["product_id"],
        keep="first",
    )

    name_map = {}
    brand_map = {}
    price_map = {}
    review_map = {}

    for row in data.to_dict("records"):

        pid = clean(row["product_id"])

        name_map[pid] = clean(row["product_name"])
        brand_map[pid] = clean(row["brand_name"])
        price_map[pid] = number(row["price_usd"])
        review_map[pid] = number(row["reviews"])

    return name_map, brand_map, price_map, review_map


# =====================================================
# 5. 评论数据关系检查
# =====================================================

def validate_reviews(
    files,
    name_map,
    brand_map,
    price_map,
):

    print("\n第三阶段：检查评论与产品关联")
    print("=" * 55)

    product_ids = set(name_map.keys())

    review_counts = Counter()

    stats = Counter()

    price_difference_sum = 0.0

    samples = []
    sample_counts = Counter()

    sample_columns = [
        "product_id",
        "product_name",
        "brand_name",
        "price_usd",
    ]

    def save_samples(
        mask,
        mismatch_type,
        chunk,
        file_path,
        row_offset,
    ):

        remaining = (
            MAX_SAMPLES - sample_counts[mismatch_type]
        )

        if remaining <= 0 or not mask.any():
            return

        selected = chunk.loc[
            mask,
            sample_columns,
        ].head(remaining).copy()

        if selected.empty:
            return

        selected["source_file"] = file_path.name

        selected["source_record_number"] = [
            row_offset + int(index) + 1
            for index in selected.index
        ]

        selected["mismatch_type"] = mismatch_type

        selected["expected_product_name"] = (
            selected["product_id"].map(name_map)
        )

        selected["expected_brand_name"] = (
            selected["product_id"].map(brand_map)
        )

        selected["expected_price_usd"] = (
            selected["product_id"].map(price_map)
        )

        samples.extend(
            selected.to_dict("records")
        )

        sample_counts[mismatch_type] += len(selected)

    total_files = len(files)

    for file_number, file_path in enumerate(files, 1):

        print(
            f"\n[{file_number}/{total_files}] "
            f"正在检查：{file_path.name}"
        )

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

            stats["total_reviews"] += len(chunk)

            ids = (
                chunk["product_id"]
                .fillna("")
                .str.strip()
            )

            # 统计评论产品数量
            valid_ids = ids[ids != ""]

            review_counts.update(
                valid_ids.value_counts().to_dict()
            )

            # 空产品ID
            empty_id = ids == ""

            stats["empty_product_id"] += int(
                empty_id.sum()
            )

            # 找不到对应产品
            unknown_id = (
                (ids != "")
                & (~ids.isin(product_ids))
            )

            stats["unknown_product_id"] += int(
                unknown_id.sum()
            )

            save_samples(
                unknown_id,
                "unknown_product_id",
                chunk,
                file_path,
                rows_seen,
            )

            # 产品名称一致性
            expected_names = (
                ids.map(name_map).fillna("")
            )

            actual_names = (
                chunk["product_name"]
                .fillna("")
                .str.strip()
            )

            name_mismatch = (
                ids.isin(product_ids)
                & (actual_names != "")
                & (expected_names != "")
                & (
                    actual_names.str.casefold()
                    != expected_names.str.casefold()
                )
            )

            stats["product_name_mismatch"] += int(
                name_mismatch.sum()
            )

            save_samples(
                name_mismatch,
                "product_name_mismatch",
                chunk,
                file_path,
                rows_seen,
            )

            # 品牌名称一致性
            expected_brands = (
                ids.map(brand_map).fillna("")
            )

            actual_brands = (
                chunk["brand_name"]
                .fillna("")
                .str.strip()
            )

            brand_mismatch = (
                ids.isin(product_ids)
                & (actual_brands != "")
                & (expected_brands != "")
                & (
                    actual_brands.str.casefold()
                    != expected_brands.str.casefold()
                )
            )

            stats["brand_name_mismatch"] += int(
                brand_mismatch.sum()
            )

            save_samples(
                brand_mismatch,
                "brand_name_mismatch",
                chunk,
                file_path,
                rows_seen,
            )

            # 价格一致性
            review_prices = pd.to_numeric(
                chunk["price_usd"],
                errors="coerce",
            )

            expected_prices = pd.to_numeric(
                ids.map(price_map),
                errors="coerce",
            )

            comparable = (
                ids.isin(product_ids)
                & review_prices.notna()
                & expected_prices.notna()
            )

            differences = (
                review_prices - expected_prices
            )

            price_diff = (
                comparable
                & (
                    differences.round(2) != 0
                )
            )

            price_equal = comparable & (~price_diff)

            stats["price_comparable"] += int(
                comparable.sum()
            )

            stats["price_equal"] += int(
                price_equal.sum()
            )

            stats["price_different"] += int(
                price_diff.sum()
            )

            stats["review_price_higher"] += int(
                (
                    price_diff
                    & (differences > 0)
                ).sum()
            )

            stats["review_price_lower"] += int(
                (
                    price_diff
                    & (differences < 0)
                ).sum()
            )

            price_difference_sum += float(
                differences[comparable].abs().sum()
            )

            save_samples(
                price_diff,
                "price_different",
                chunk,
                file_path,
                rows_seen,
            )

            rows_seen += len(chunk)

        print(
            f"完成：{file_path.name}，"
            f"已累计 {stats['total_reviews']:,} 条评论"
        )

    return (
        stats,
        review_counts,
        samples,
        price_difference_sum,
    )


# =====================================================
# 6. 检查产品评论数与实际评论数量
# =====================================================

def validate_review_counts(
    products,
    review_counts,
    review_map,
):

    print("\n第四阶段：检查产品评论数")
    print("=" * 55)

    stats = Counter()

    for row in products.to_dict("records"):

        pid = clean(row["product_id"])

        expected = review_map.get(pid)

        actual = review_counts.get(pid, 0)

        if expected is None:
            stats["missing_expected_count"] += 1
            continue

        stats["comparable_products"] += 1

        if abs(expected - actual) < 0.000001:
            stats["matched_products"] += 1

        elif actual > expected:
            stats["actual_greater"] += 1

        else:
            stats["actual_less"] += 1

    return stats


# =====================================================
# 7. 生成报告
# =====================================================

def generate_report(
    products,
    duplicate_ids,
    brand_stats,
    review_stats,
    count_stats,
    price_difference_sum,
    samples,
):

    DOCS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    total = review_stats["total_reviews"]

    comparable = review_stats["price_comparable"]

    average_price_diff = (
        price_difference_sum / comparable
        if comparable else 0
    )

    lines = [

        "# GlowTrend 产品关系一致性校验报告",

        "",

        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",

        "",

        "## 一、产品数据",

        "",

        f"- 产品记录数：{len(products):,}",

        f"- 重复产品ID涉及记录数：{duplicate_ids:,}",

        "",

        "## 二、品牌映射检查",

        "",

        f"- 品牌ID数量：{brand_stats['brand_id_count']:,}",

        f"- 品牌名称数量：{brand_stats['brand_name_count']:,}",

        f"- 一个ID对应多个名称：{brand_stats['brand_id_conflicts']:,}",

        f"- 一个名称对应多个ID：{brand_stats['brand_name_conflicts']:,}",

        "",

        "## 三、产品与评论关联",

        "",

        f"- 评论总数：{total:,}",

        f"- 空产品ID：{review_stats['empty_product_id']:,}",

        f"- 未匹配产品ID：{review_stats['unknown_product_id']:,}",

        f"- 产品名称不一致：{review_stats['product_name_mismatch']:,}",

        f"- 品牌名称不一致：{review_stats['brand_name_mismatch']:,}",

        "",

        "## 四、价格差异检查",

        "",

        f"- 可比较记录数：{comparable:,}",

        f"- 价格相同记录数：{review_stats['price_equal']:,}",

        f"- 价格不同记录数：{review_stats['price_different']:,}",

        f"- 评论价格高于产品当前价格：{review_stats['review_price_higher']:,}",

        f"- 评论价格低于产品当前价格：{review_stats['review_price_lower']:,}",

        f"- 平均绝对价格差：${average_price_diff:.2f}",

        "",

        "## 五、产品评论数量检查",

        "",

        f"- 可比较产品数：{count_stats['comparable_products']:,}",

        f"- 数量完全一致：{count_stats['matched_products']:,}",

        f"- 实际评论数大于产品汇总数：{count_stats['actual_greater']:,}",

        f"- 实际评论数小于产品汇总数：{count_stats['actual_less']:,}",

        f"- 产品汇总评论数缺失：{count_stats['missing_expected_count']:,}",

        "",

        "## 六、调查结论与注意事项",

        "",

        "1. 产品ID未匹配记录需要调查，不能直接丢弃。",

        "2. 品牌ID与品牌名称映射需要保持稳定。",

        "3. 评论价格可能反映历史价格，不应直接覆盖产品当前价格。",

        "4. 产品汇总评论数与数据集评论数可能存在统计口径差异。",

        "5. 本脚本只检查数据，不删除或修改原始CSV。",

        "6. 名称差异可能来自命名更新或数据源差异，需要结合样本判断。",

        "",

        "## 七、异常样本",

        "",

        f"异常样本文件：{SAMPLE_FILE.relative_to(ROOT)}",

        "",

        f"本次导出异常样本：{len(samples):,} 条。",

    ]

    REPORT_FILE.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    sample_df = pd.DataFrame(samples)

    sample_df.to_csv(
        SAMPLE_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    print("\n报告生成成功！")
    print(f"报告：{REPORT_FILE}")
    print(f"样本：{SAMPLE_FILE}")


# =====================================================
# 8. 主程序
# =====================================================

def main():

    print("=" * 60)
    print("GlowTrend 第五阶段：关系一致性校验")
    print("=" * 60)

    if not PRODUCT_FILE.exists():
        raise FileNotFoundError(PRODUCT_FILE)

    review_files = sorted(
        RAW_DIR.glob("reviews_*.csv")
    )

    if not review_files:
        raise FileNotFoundError("没有找到评论文件")

    products, duplicate_ids = load_products()

    brand_stats = validate_brands(products)

    name_map, brand_map, price_map, review_map = (
        build_product_lookup(products)
    )

    (
        review_stats,
        review_counts,
        samples,
        price_difference_sum,
    ) = validate_reviews(
        review_files,
        name_map,
        brand_map,
        price_map,
    )

    count_stats = validate_review_counts(
        products,
        review_counts,
        review_map,
    )

    generate_report(
        products,
        duplicate_ids,
        brand_stats,
        review_stats,
        count_stats,
        price_difference_sum,
        samples,
    )

    print("\n" + "=" * 60)
    print("GlowTrend 关系一致性校验完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
