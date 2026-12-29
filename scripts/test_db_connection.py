
from getpass import getpass

import psycopg


def main():

    print("=" * 50)
    print("GlowTrend PostgreSQL Connection Test")
    print("=" * 50)

    password = getpass("请输入 PostgreSQL 密码：")

    try:

        with psycopg.connect(
            host="localhost",
            port=5432,
            dbname="glowtrend",
            user="postgres",
            password=password,
            connect_timeout=10,
        ) as conn:

            with conn.cursor() as cursor:

                # 检查当前数据库
                cursor.execute(
                    "SELECT current_database(), current_user;"
                )

                database, user = cursor.fetchone()

                print("\n数据库连接成功！")
                print(f"当前数据库：{database}")
                print(f"当前用户：{user}")

                # 检查数据表和视图
                cursor.execute("""
                    SELECT table_name, table_type
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)

                print("\n数据库对象：")

                for name, object_type in cursor.fetchall():
                    print(f"  {name}: {object_type}")

                # 检查现有数据量
                cursor.execute("""
                    SELECT
                        (SELECT COUNT(*) FROM brands),
                        (SELECT COUNT(*) FROM products),
                        (SELECT COUNT(*) FROM reviews);
                """)

                brands, products, reviews = cursor.fetchone()

                print("\n当前数据量：")
                print(f"品牌：{brands:,}")
                print(f"产品：{products:,}")
                print(f"评论：{reviews:,}")

    except psycopg.Error as exc:

        print("\n数据库连接或查询失败：")
        print(exc)

        raise SystemExit(1)


if __name__ == "__main__":
    main()
