
import sqlglot
from sqlglot import exp


PRODUCT_AVERAGE_COLUMN = "actual_average_rating"
PRODUCT_REVIEW_COUNT_COLUMN = "actual_review_count"
PRODUCT_ID_COLUMN = "product_id"
REVIEWS_TABLE = "reviews"

# 这些表/视图代表“产品”范围。只有查询同时涉及产品范围与评论，
# 才需要检查“品牌全部产品数量”是否被 INNER JOIN reviews 缩小。
PRODUCT_SCOPE_TABLES = {
    "brands",
    "products",
    "product_review_stats",
}

# CASE / FILTER 条件引用这些评论字段时，说明是有评论条件的子集计数，
# 不代表默认的“品牌全部产品数量”。
REVIEW_CONDITION_COLUMNS = {
    "review_id",
    "rating",
    "is_recommended",
    "submission_time",
    "review_text",
    "review_title",
    "helpfulness",
    "skin_tone",
    "eye_color",
    "skin_type",
    "hair_color",
    "author_id",
}


def _references_column(node, column_name):
    """判断表达式子树是否引用了指定字段。"""

    return any(
        isinstance(item, exp.Column)
        and item.name.lower() == column_name
        for item in node.walk()
    )


def _references_any_column(node, column_names):
    """判断表达式子树是否引用了指定字段集合中的任一字段。"""

    return any(
        isinstance(item, exp.Column)
        and item.name.lower() in column_names
        for item in node.walk()
    )


def _case_is_review_conditioned(case_node):
    """判断 CASE 条件是否引用了评论字段。"""

    conditions = []

    if case_node.this is not None:
        conditions.append(case_node.this)

    for if_node in case_node.args.get("ifs") or []:
        if if_node.this is not None:
            conditions.append(if_node.this)

    return any(
        _references_any_column(
            condition,
            REVIEW_CONDITION_COLUMNS,
        )
        for condition in conditions
    )


def _is_plain_product_count(node):
    """
    判断 COUNT 节点是否为默认的“全部产品数量”计数。

    COUNT(DISTINCT p.product_id) 属于默认产品计数；
    带有评论字段条件（CASE/FILTER）的计数属于有评论产品的条件计数。
    """

    if not isinstance(node, exp.Count):
        return False

    if not _references_column(node, PRODUCT_ID_COLUMN):
        return False

    if any(
        _case_is_review_conditioned(case_node)
        for case_node in node.find_all(exp.Case)
    ):
        return False

    parent = node.parent

    while isinstance(parent, exp.Filter):
        if _references_any_column(
            parent,
            REVIEW_CONDITION_COLUMNS,
        ):
            return False
        parent = parent.parent

    return True


def _nearest_select(node):
    """返回节点所属的最近一层 SELECT。"""

    parent = node.parent

    while parent is not None:
        if isinstance(parent, exp.Select):
            return parent
        parent = parent.parent

    return None


def _unwrap_source(source):
    """剥离别名、子查询和 LATERAL 包装，取得真实来源节点。"""

    while isinstance(
        source,
        (exp.Alias, exp.Subquery, exp.Lateral),
    ):
        if source.this is None:
            break
        source = source.this

    return source


def _iter_direct_sources(select):
    """
    遍历 SELECT 的直接来源。

    返回 (source, optional)：
    optional=True 表示该来源位于 LEFT JOIN 右侧，
    不会排除左侧没有匹配行。
    """

    from_expression = (
        select.args.get("from_")
        or select.args.get("from")
    )

    if (
        from_expression is not None
        and from_expression.this is not None
    ):
        yield from_expression.this, False

    for join in select.args.get("joins") or []:

        if join.this is None:
            continue

        side = (join.side or "").upper()
        yield join.this, side == "LEFT"


def _cte_has_nonoptional_reviews(
    cte_name,
    cte_map,
    visited,
):
    key = ("reviews", cte_name)

    if key in visited:
        return False

    visited.add(key)

    try:
        return _query_has_nonoptional_reviews(
            cte_map[cte_name],
            cte_map,
            visited,
        )
    finally:
        visited.discard(key)


def _source_has_nonoptional_reviews(
    source,
    cte_map,
    visited,
):
    source = _unwrap_source(source)

    if isinstance(source, exp.Table):

        name = source.name.lower()
        has_schema = source.args.get("db") is not None

        if not has_schema and name in cte_map:
            return _cte_has_nonoptional_reviews(
                name,
                cte_map,
                visited,
            )

        return name == REVIEWS_TABLE

    if isinstance(source, (exp.Select, exp.SetOperation)):
        return _query_has_nonoptional_reviews(
            source,
            cte_map,
            visited,
        )

    return False


def _query_has_nonoptional_reviews(
    query,
    cte_map,
    visited,
):
    query = _unwrap_source(query)

    if isinstance(query, exp.Select):
        return _select_has_nonoptional_reviews(
            query,
            cte_map,
            visited,
        )

    if isinstance(query, exp.SetOperation):
        for branch in (query.left, query.right):
            if (
                branch is not None
                and _query_has_nonoptional_reviews(
                    branch,
                    cte_map,
                    visited,
                )
            ):
                return True

    return False


def _select_has_nonoptional_reviews(
    select,
    cte_map,
    visited,
):
    for source, optional in _iter_direct_sources(select):

        if optional:
            continue

        if _source_has_nonoptional_reviews(
            source,
            cte_map,
            visited,
        ):
            return True

    return False


def _cte_has_table(
    cte_name,
    table_names,
    cte_map,
    visited,
):
    key = (
        "table",
        cte_name,
        tuple(sorted(table_names)),
    )

    if key in visited:
        return False

    visited.add(key)

    try:
        return _query_has_table(
            cte_map[cte_name],
            table_names,
            cte_map,
            visited,
        )
    finally:
        visited.discard(key)


def _source_has_table(
    source,
    table_names,
    cte_map,
    visited,
):
    source = _unwrap_source(source)

    if isinstance(source, exp.Table):

        name = source.name.lower()
        has_schema = source.args.get("db") is not None

        if not has_schema and name in cte_map:
            return _cte_has_table(
                name,
                table_names,
                cte_map,
                visited,
            )

        return name in table_names

    if isinstance(source, (exp.Select, exp.SetOperation)):
        return _query_has_table(
            source,
            table_names,
            cte_map,
            visited,
        )

    return False


def _query_has_table(
    query,
    table_names,
    cte_map,
    visited,
):
    query = _unwrap_source(query)

    if isinstance(query, exp.Select):
        return _select_has_table(
            query,
            table_names,
            cte_map,
            visited,
        )

    if isinstance(query, exp.SetOperation):
        for branch in (query.left, query.right):
            if (
                branch is not None
                and _query_has_table(
                    branch,
                    table_names,
                    cte_map,
                    visited,
                )
            ):
                return True

    return False


def _select_has_table(
    select,
    table_names,
    cte_map,
    visited,
):
    for source, _optional in _iter_direct_sources(select):
        if _source_has_table(
            source,
            table_names,
            cte_map,
            visited,
        ):
            return True

    return False


def _validate_product_count_reviews(tree):
    """
    防止品牌统计用 INNER JOIN reviews 缩小 product_count。

    仅当查询同时满足以下条件时拒绝：
    1. 当前 SELECT 计算未被评论条件限制的产品数量；
    2. 该 SELECT 的 FROM/JOIN 来源中，reviews 不是 LEFT JOIN 的可选一侧；
    3. 查询范围涉及品牌、产品或产品评论统计视图。

    只从 reviews 统计“有评论的产品数量”的查询不在此列。
    """

    cte_map = {}

    for cte in tree.find_all(exp.CTE):

        name = cte.alias_or_name

        if name and cte.this is not None:
            cte_map[name.lower()] = cte.this

    for select in tree.find_all(exp.Select):

        has_plain_product_count = any(
            _is_plain_product_count(count_node)
            and _nearest_select(count_node) is select
            for count_node in select.find_all(exp.Count)
        )

        if not has_plain_product_count:
            continue

        if not _select_has_nonoptional_reviews(
            select,
            cte_map,
            set(),
        ):
            continue

        if not _select_has_table(
            select,
            PRODUCT_SCOPE_TABLES,
            cte_map,
            set(),
        ):
            continue

        raise ValueError(
            "业务口径错误：品牌产品数量 product_count 默认表示"
            "品牌关联的全部产品，包括没有评论的产品。"
            "品牌产品数量与评论指标联合统计时，必须使用 "
            "LEFT JOIN products 和 LEFT JOIN reviews，并使用 "
            "COUNT(DISTINCT p.product_id)；禁止使用 "
            "INNER JOIN reviews 排除没有评论的产品。"
            "如用户明确要求统计有评论的产品数量，请使用 "
            "COUNT(DISTINCT CASE WHEN r.review_id IS NOT NULL "
            "THEN p.product_id END)。"
        )


def validate_business_sql(sql):
    """
    GlowTrend SQL 业务规则校验。

    当前检查：
    1. 禁止直接平均产品级平均评分（包括 CAST 包装后的写法）。
    2. 使用 product_review_stats 跨产品汇总平均评分时，
       必须按 actual_review_count 加权：
       SUM(actual_average_rating * actual_review_count)
       / NULLIF(SUM(actual_review_count), 0)
    3. 品牌整体平均评分应基于原始评论评分计算。
    4. 品牌产品数量默认包含没有评论的产品；
       计算全部产品数量时，reviews 必须是 LEFT JOIN 的可选一侧，
       不得用 INNER JOIN reviews 缩小 product_count。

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

    if uses_product_stats:

        # 1. 禁止直接对产品平均评分再次求平均
        for avg_node in tree.find_all(exp.Avg):

            references_product_average = any(
                isinstance(node, exp.Column)
                and node.name.lower()
                == PRODUCT_AVERAGE_COLUMN
                for node in avg_node.walk()
            )

            if references_product_average:
                raise ValueError(
                    "业务口径错误：不能直接对产品级平均评分"
                    "使用 AVG()。这会让每个产品获得相同权重。"
                    "计算品牌整体平均评分时，应使用 "
                    "AVG(r.rating) 直接统计原始评论评分。"
                )

        # 2. 禁止用 SUM(actual_average_rating) / COUNT(*)
        #    等未加权写法代替按评论数量加权的平均评分。
        for division in tree.find_all(exp.Div):

            numerator = division.this
            denominator = division.expression

            product_average_sums = [
                sum_node
                for sum_node in numerator.find_all(exp.Sum)
                if _references_column(
                    sum_node,
                    PRODUCT_AVERAGE_COLUMN,
                )
            ]

            if not product_average_sums:
                continue

            for sum_node in product_average_sums:

                if not _references_column(
                    sum_node,
                    PRODUCT_REVIEW_COUNT_COLUMN,
                ):
                    raise ValueError(
                        "业务口径错误：使用 product_review_stats "
                        "计算整体平均评分时，必须按 "
                        "actual_review_count 加权，公式为 "
                        "SUM(actual_average_rating * "
                        "actual_review_count) "
                        "/ NULLIF(SUM(actual_review_count), 0)。"
                    )

            denominator_uses_review_count = any(
                isinstance(node, exp.Sum)
                and _references_column(
                    node,
                    PRODUCT_REVIEW_COUNT_COLUMN,
                )
                for node in denominator.walk()
            )

            if not denominator_uses_review_count:
                raise ValueError(
                    "业务口径错误：产品级平均评分的加权分母必须是 "
                    "SUM(actual_review_count)，不得使用 COUNT(*) "
                    "等未加权分母。"
                )

    # 3. 品牌产品数量默认包含无评论产品，禁止用 INNER JOIN
    #    reviews 等方式在统计全部产品数量时排除无评论产品。
    _validate_product_count_reviews(tree)

    return sql
