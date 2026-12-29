
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# 加载项目根目录下的 .env
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def get_client():
    """创建 DeepSeek API 客户端"""

    api_key = os.getenv("DEEPSEEK_API_KEY")

    if not api_key:
        raise ValueError("未配置 DeepSeek API Key")

    return OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
        timeout=60,
    )


def main():
    client = get_client()

    print("正在连接 DeepSeek...")

    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=[
            {
                "role": "system",
                "content": "你是 GlowTrend 美妆消费研究助手。"
            },
            {
                "role": "user",
                "content": "你好，请用一句话介绍自己。"
            }
        ],
        extra_body={
            "thinking": {"type": "disabled"}
        },
        max_tokens=256,
    )

    print("\nDeepSeek API 调用成功！")
    print("模型：", response.model)
    print("回复：", response.choices[0].message.content)
    print("Token 用量：", response.usage.total_tokens)


if __name__ == "__main__":
    main()
