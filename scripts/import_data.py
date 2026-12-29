
from pathlib import Path
from getpass import getpass
from decimal import Decimal
from time import perf_counter
import ast

import pandas as pd
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb


# ==========================================
# 1. 项目配置
# ==========================================

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

CHUNK_SIZE = 20000

EXPECTED_COUNTS = (304, 8494, 1094411)

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "glowtrend",
    "user": "postgres",
    "connect_timeout": 10,
}


# ==========================================
# 2. 字段类型转换函数
# ==========================================

def text_value(value):
    """缺失值和空字符串转换为 None。"""
    if pd.isna(value):
        return None

    value = str(value)

    if not value.strip():
        return None

    return value


def decimal_value(value):
    """将价格、评分等字段转换为 Decimal。"""
    value = text_value(value)

    if value is None:
        return None

    result = Decimal(value)

    if not result.is_finite():
        raise ValueError("Non-finite numeric value")

    return result


def int_value(value):
    """将整数或 1.0 形式的字符串转换为整数。"""
    value = decimal_value(value)

    if value is None:
        return None

    if value != value.to_integral_value():
        raise ValueError(f"Invalid integer: {value}")

    return int(value)


def bool_value(value):
    """将 0、1 转换为 PostgreSQL 布尔类型。"""
    value = int_value(value)

    if value is None:
        return None

    if value not in (0, 1):
        raise ValueError(f"Invalid boolean: {value}")

    return bool(value)


def json_value(value):
    """将字符串形式的列表转换为 JSONB。"""
    value = text_value(value)

    if value is None:
        return None

    parsed = ast.literal_eval(value)

    if not isinstance(parsed, list):
        raise ValueError("Expected a list")

    return Jsonb(parsed)


# ==========================================
# 3. 通用 COPY 批量导入函数
# ==========================================

def copy_rows(cursor, table, columns, rows):

    statement = sql.SQL(
        "COPY {}.{} ({}) FROM STDIN"
    ).format(
        sql.Identifier("public"),
        sql.Identifier(table),
        sql.SQL(", ").join(
            sql.Identifier(col) for col in columns
        ),
    )

    count = 0

    with cursor.copy(statement) as copy:

        for row in rows:
            copy.write_row(row)
            count += 1

    return count


# ==========================================
# 4. 导入品牌数据
# ==========================================

def import_brands(cursor, products):

    brands = products[
        ["brand_id", "brand_name"]
    ].drop_duplicates()

    rows = (
        (
            int_value(row.brand_id),
            text_value(row.brand_name).strip(),
        )
        for row in brands.itertuples(index=False)
    )

    count = copy_rows(
        cursor,
        "brands",
        ["brand_id", "brand_name"],
        rows,
    )

    print(f"品牌导入完成：{count:,} 条")

    return count


# ==========================================
# 5. 导入产品数据
# ==========================================

PRODUCT_FIELDS = [
    ("product_id", "product_id", text_value),
    ("brand_id", "brand_id", int_value),
    ("product_name", "product_name", text_value),
    ("loves_count", "loves_count", int_value),
    ("average_rating", "rating", decimal_value),
    ("source_review_count", "reviews", int_value),
    ("size", "size", text_value),
    ("variation_type", "variation_type", text_value),
    ("variation_value", "variation_value", text_value),
    ("variation_desc", "variation_desc", text_value),
    ("ingredients", "ingredients", json_value),
    ("price_usd", "price_usd", decimal_value),
    ("value_price_usd", "value_price_usd", decimal_value),
    ("sale_price_usd", "sale_price_usd", decimal_value),
    ("limited_edition", "limited_edition", bool_value),
    ("is_new", "new", bool_value),
    ("online_only", "online_only", bool_value),
    ("out_of_stock", "out_of_stock", bool_value),
    ("sephora_exclusive", "sephora_exclusive", bool_value),
    ("highlights", "highlights", json_value),
    ("primary_category", "primary_category", text_value),
    ("secondary_category", "secondary_category", text_value),
    ("tertiary_category", "tertiary_category", text_value),
    ("child_count", "child_count", int_value),
    ("child_max_price", "child_max_price", decimal_value),
    ("child_min_price", "child_min_price", decimal_value),
]


def convert_fields(record, fields, location):

    values = []

    for target, source, converter in fields:

        try:
            value = converter(record[source])

            if source == "product_id" and value is not None:
                value = value.strip()

            values.append(value)

        except Exception as exc:
            raise ValueError(
                f"{location}, field={source}: "
                f"{type(exc).__name__}"
            ) from exc

    return tuple(values)


def import_products(cursor, products):

    def rows():

        for index, record in enumerate(
            products.to_dict("records"),
            start=1,
        ):

            yield convert_fields(
                record,
                PRODUCT_FIELDS,
                f"product_info.csv record {index}",
            )

    columns = [
        field[0] for field in PRODUCT_FIELDS
    ]

    count = copy_rows(
        cursor,
        "products",
        columns,
        rows(),
    )

    print(f"产品导入完成：{count:,} 条")

    return count


# ==========================================
# 6. 导入评论数据
# ==========================================

REVIEW_FIELDS = [
    ("product_id", "product_id", text_value),
    ("author_id", "author_id", text_value),
    ("rating", "rating", int_value),
    ("is_recommended", "is_recommended", bool_value),
    ("helpfulness", "helpfulness", decimal_value),
    ("total_feedback_count", "total_feedback_count", int_value),
    ("total_neg_feedback_count", "total_neg_feedback_count", int_value),
    ("total_pos_feedback_count", "total_pos_feedback_count", int_value),
    ("review_text", "review_text", text_value),
    ("review_title", "review_title", text_value),
    ("skin_tone", "skin_tone", text_value),
    ("eye_color", "eye_color", text_value),
    ("skin_type", "skin_type", text_value),
    ("hair_color", "hair_color", text_value),
]


def import_reviews(cursor):

    files = sorted(
        RAW_DIR.glob("reviews_*.csv")
    )

    if len(files) != 5:
        raise ValueError(
            f"Expected 5 review files, found {len(files)}"
        )

    columns = [
        field[0] for field in REVIEW_FIELDS
    ] + [
        "submission_time",
        "source_file",
        "source_row_number",
    ]

    total = 0

    for file_path in files:

        print(f"\n正在导入：{file_path.name}")

        file_count = 0

        reader = pd.read_csv(
            file_path,
            dtype="string",
            chunksize=CHUNK_SIZE,
            encoding="utf-8-sig",
        )

        for chunk in reader:

            dates = pd.to_datetime(
                chunk["submission_time"],
                errors="raise",
                utc=True,
                format="mixed",
            )

            if dates.isna().any():
                raise ValueError(
                    f"Missing dates in {file_path.name}"
                )

            def rows():

                for index, (record, date) in enumerate(
                    zip(
                        chunk.to_dict("records"),
                        dates,
                    ),
                    start=1,
                ):

                    source_row = file_count + index

                    values = convert_fields(
                        record,
                        REVIEW_FIELDS,
                        f"{file_path.name} record {source_row}",
                    )

                    yield values + (
                        date.date(),
                        file_path.name,
                        source_row,
                    )

            imported = copy_rows(
                cursor,
                "reviews",
                columns,
                rows(),
            )

            file_count += imported
            total += imported

            print(
                f"  当前文件：{file_count:,} 条，"
                f"累计：{total:,} 条",
                flush=True,
            )

        print(
            f"文件导入完成：{file_path.name}"
        )

    return total


# ==========================================
# 7. 检查数据库记录数量
# ==========================================

def get_counts(cursor):

    cursor.execute("""
        SELECT
            (SELECT COUNT(*) FROM public.brands),
            (SELECT COUNT(*) FROM public.products),
            (SELECT COUNT(*) FROM public.reviews);
    """)

    return cursor.fetchone()


def validate_import(cursor):

    counts = get_counts(cursor)

    print("\n导入数量检查：")

    print(f"品牌：{counts[0]:,}")
    print(f"产品：{counts[1]:,}")
    print(f"评论：{counts[2]:,}")

    if counts != EXPECTED_COUNTS:
        raise ValueError(
            f"Count mismatch: "
            f"expected={EXPECTED_COUNTS}, "
            f"actual={counts}"
        )

    print("数据数量校验通过！")


# ==========================================
# 8. 主程序
# ==========================================

def main():

    start = perf_counter()

    print("=" * 55)
    print("GlowTrend ETL 数据导入")
    print("=" * 55)

    password = getpass(
        "请输入 PostgreSQL 密码："
    )

    try:

        products = pd.read_csv(
            RAW_DIR / "product_info.csv",
            dtype="string",
            encoding="utf-8-sig",
        )

        with psycopg.connect(
            **DB_CONFIG,
            password=password,
        ) as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    LOCK TABLE
                        public.brands,
                        public.products,
                        public.reviews
                    IN SHARE ROW EXCLUSIVE MODE;
                """)

                # 防止重复导入
                existing = get_counts(cursor)

                if any(existing):
                    raise RuntimeError(
                        f"Tables are not empty: {existing}"
                    )

                print("\n数据库连接成功！")

                print("\n第一阶段：导入品牌")
                import_brands(cursor, products)

                print("\n第二阶段：导入产品")
                import_products(cursor, products)

                print("\n第三阶段：导入评论")
                import_reviews(cursor)

                print("\n第四阶段：校验数据")
                validate_import(cursor)

        # 退出连接上下文后，事务已成功提交
        elapsed = perf_counter() - start

        print("\n" + "=" * 55)
        print("GlowTrend 数据导入成功！")
        print(f"总耗时：{elapsed:.2f} 秒")
        print("=" * 55)

    except Exception as exc:

        print("\n数据导入失败：")
        print(exc)
        print("未提交的导入事务将自动回滚。")

        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
