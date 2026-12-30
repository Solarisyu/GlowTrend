
import sqlglot
from sqlglot import exp


def validate_business_sql(sql):
    """
    GlowTrend SQL 业务规则校验。

    当前检查：
    1. 禁止直接平均产品级平均评分。
    2. 品牌整体平均评分应基于原始评论评分计算。

    注意：这是针对已知业务口径的确定性检查，
    不代表能够自动证明所有 SQL 的业务正确性。
    """

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("业务校验：SQL 不能为空")

    try:
        statements = [
            item
            for item in sqlglot.parse(sql, read="postgres")
            if item is not None
        ]
    except Exception as exc:
        raise ValueError(
            f"业务校验：SQL 解析失败: {exc}"
        ) from exc

    if len(statements) != 1:
        raise ValueError("业务校验：只允许一条 SQL")

    tree = statements[0]

    # 检查是否使用产品评论统计视图
    uses_product_stats = any(
        isinstance(table, exp.Table)
        and table.name.lower() == "product_review_stats"
        for table in tree.find_all(exp.Table)
    )

    if not uses_product_stats:
        return sql

    # 禁止直接对产品平均评分再次求平均
    for avg_node in tree.find_all(exp.Avg):

        references_product_average = any(
            isinstance(node, exp.Column)
            and node.name.lower() == "actual_average_rating"
            for node in avg_node.walk()
        )

        if references_product_average:
            raise ValueError(
                "业务口径错误：不能直接对产品级平均评分"
                "使用 AVG()。这会让每个产品获得相同权重。"
                "计算品牌整体平均评分时，应使用 "
                "AVG(r.rating) 直接统计原始评论评分。"
            )

    return sql
