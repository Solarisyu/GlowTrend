
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# 加载项目根目录下的环境变量
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    """建立 PostgreSQL 数据库连接"""

    return psycopg.connect(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "glowtrend"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
        connect_timeout=5,
    )


if __name__ == "__main__":
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        current_database(),
                        current_user,
                        version();
                """)

                result = cur.fetchone()

                print("数据库连接成功！")
                print("数据库：", result[0])
                print("用户：", result[1])
                print("版本：", result[2].split(",")[0])

    except Exception as e:
        print("数据库连接失败：", e)
        raise
