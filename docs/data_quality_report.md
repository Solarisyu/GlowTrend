# GlowTrend 数据质量检查报告

生成时间：2026-12-28 13:19:11

检查文件数量：6

## product_info.csv

- 文件大小：7.55 MB
- 数据行数：8,494
- 字段数量：27

### 字段与数据类型

| 字段 | 数据类型 | 缺失数量 | 缺失比例 |
|---|---|---:|---:|
| product_id | str | 0 | 0.00% |
| product_name | str | 0 | 0.00% |
| brand_id | int64 | 0 | 0.00% |
| brand_name | str | 0 | 0.00% |
| loves_count | int64 | 0 | 0.00% |
| rating | float64 | 278 | 3.27% |
| reviews | float64 | 278 | 3.27% |
| size | str | 1,631 | 19.20% |
| variation_type | str | 1,444 | 17.00% |
| variation_value | str | 1,598 | 18.81% |
| variation_desc | str | 7,244 | 85.28% |
| ingredients | str | 945 | 11.13% |
| price_usd | float64 | 0 | 0.00% |
| value_price_usd | float64 | 8,043 | 94.69% |
| sale_price_usd | float64 | 8,224 | 96.82% |
| limited_edition | int64 | 0 | 0.00% |
| new | int64 | 0 | 0.00% |
| online_only | int64 | 0 | 0.00% |
| out_of_stock | int64 | 0 | 0.00% |
| sephora_exclusive | int64 | 0 | 0.00% |
| highlights | str | 2,207 | 25.98% |
| primary_category | str | 0 | 0.00% |
| secondary_category | str | 8 | 0.09% |
| tertiary_category | str | 990 | 11.66% |
| child_count | int64 | 0 | 0.00% |
| child_max_price | float64 | 5,740 | 67.58% |
| child_min_price | float64 | 5,740 | 67.58% |

### 重复记录检查

- 数据块内部重复行数：0
- 注意：尚未检测跨数据块重复行。

## reviews_0-250.csv

- 文件大小：269.18 MB
- 数据行数：602,130
- 字段数量：19

### 字段与数据类型

| 字段 | 数据类型 | 缺失数量 | 缺失比例 |
|---|---|---:|---:|
| Unnamed: 0 | int64 | 0 | 0.00% |
| author_id | object | 0 | 0.00% |
| rating | int64 | 0 | 0.00% |
| is_recommended | float64 | 117,486 | 19.51% |
| helpfulness | float64 | 331,832 | 55.11% |
| total_feedback_count | int64 | 0 | 0.00% |
| total_neg_feedback_count | int64 | 0 | 0.00% |
| total_pos_feedback_count | int64 | 0 | 0.00% |
| submission_time | str | 0 | 0.00% |
| review_text | str | 999 | 0.17% |
| review_title | str | 167,011 | 27.74% |
| skin_tone | str | 106,056 | 17.61% |
| eye_color | str | 138,488 | 23.00% |
| skin_type | str | 74,683 | 12.40% |
| hair_color | str | 141,081 | 23.43% |
| product_id | str | 0 | 0.00% |
| product_name | str | 0 | 0.00% |
| brand_name | str | 0 | 0.00% |
| price_usd | float64 | 0 | 0.00% |

### 重复记录检查

- 数据块内部重复行数：0
- 注意：尚未检测跨数据块重复行。

### 产品 ID 关联检查

- 评论产品 ID 数量：602,130
- 匹配产品 ID 数量：602,130
- 匹配率：100.00%

## reviews_1250-end.csv

- 文件大小：23.07 MB
- 数据行数：49,977
- 字段数量：19

### 字段与数据类型

| 字段 | 数据类型 | 缺失数量 | 缺失比例 |
|---|---|---:|---:|
| Unnamed: 0 | int64 | 0 | 0.00% |
| author_id | object | 0 | 0.00% |
| rating | int64 | 0 | 0.00% |
| is_recommended | float64 | 3,817 | 7.64% |
| helpfulness | float64 | 13,455 | 26.92% |
| total_feedback_count | int64 | 0 | 0.00% |
| total_neg_feedback_count | int64 | 0 | 0.00% |
| total_pos_feedback_count | int64 | 0 | 0.00% |
| submission_time | str | 0 | 0.00% |
| review_text | str | 59 | 0.12% |
| review_title | str | 14,378 | 28.77% |
| skin_tone | str | 7,201 | 14.41% |
| eye_color | str | 6,260 | 12.53% |
| skin_type | str | 3,631 | 7.27% |
| hair_color | str | 8,851 | 17.71% |
| product_id | str | 0 | 0.00% |
| product_name | str | 0 | 0.00% |
| brand_name | str | 0 | 0.00% |
| price_usd | float64 | 0 | 0.00% |

### 重复记录检查

- 数据块内部重复行数：0
- 注意：尚未检测跨数据块重复行。

### 产品 ID 关联检查

- 评论产品 ID 数量：49,977
- 匹配产品 ID 数量：49,977
- 匹配率：100.00%

## reviews_250-500.csv

- 文件大小：95.65 MB
- 数据行数：206,725
- 字段数量：19

### 字段与数据类型

| 字段 | 数据类型 | 缺失数量 | 缺失比例 |
|---|---|---:|---:|
| Unnamed: 0 | int64 | 0 | 0.00% |
| author_id | object | 0 | 0.00% |
| rating | int64 | 0 | 0.00% |
| is_recommended | float64 | 25,986 | 12.57% |
| helpfulness | float64 | 107,874 | 52.18% |
| total_feedback_count | int64 | 0 | 0.00% |
| total_neg_feedback_count | int64 | 0 | 0.00% |
| total_pos_feedback_count | int64 | 0 | 0.00% |
| submission_time | str | 0 | 0.00% |
| review_text | str | 172 | 0.08% |
| review_title | str | 59,728 | 28.89% |
| skin_tone | str | 26,799 | 12.96% |
| eye_color | str | 33,774 | 16.34% |
| skin_type | str | 16,749 | 8.10% |
| hair_color | str | 36,544 | 17.68% |
| product_id | str | 0 | 0.00% |
| product_name | str | 0 | 0.00% |
| brand_name | str | 0 | 0.00% |
| price_usd | float64 | 0 | 0.00% |

### 重复记录检查

- 数据块内部重复行数：0
- 注意：尚未检测跨数据块重复行。

### 产品 ID 关联检查

- 评论产品 ID 数量：206,725
- 匹配产品 ID 数量：206,725
- 匹配率：100.00%

## reviews_500-750.csv

- 文件大小：53.7 MB
- 数据行数：116,262
- 字段数量：19

### 字段与数据类型

| 字段 | 数据类型 | 缺失数量 | 缺失比例 |
|---|---|---:|---:|
| Unnamed: 0 | int64 | 0 | 0.00% |
| author_id | object | 0 | 0.00% |
| rating | int64 | 0 | 0.00% |
| is_recommended | float64 | 11,803 | 10.15% |
| helpfulness | float64 | 56,424 | 48.53% |
| total_feedback_count | int64 | 0 | 0.00% |
| total_neg_feedback_count | int64 | 0 | 0.00% |
| total_pos_feedback_count | int64 | 0 | 0.00% |
| submission_time | str | 0 | 0.00% |
| review_text | str | 125 | 0.11% |
| review_title | str | 33,981 | 29.23% |
| skin_tone | str | 15,235 | 13.10% |
| eye_color | str | 16,443 | 14.14% |
| skin_type | str | 8,889 | 7.65% |
| hair_color | str | 19,735 | 16.97% |
| product_id | str | 0 | 0.00% |
| product_name | str | 0 | 0.00% |
| brand_name | str | 0 | 0.00% |
| price_usd | float64 | 0 | 0.00% |

### 重复记录检查

- 数据块内部重复行数：0
- 注意：尚未检测跨数据块重复行。

### 产品 ID 关联检查

- 评论产品 ID 数量：116,262
- 匹配产品 ID 数量：116,262
- 匹配率：100.00%

## reviews_750-1250.csv

- 文件大小：55.29 MB
- 数据行数：119,317
- 字段数量：19

### 字段与数据类型

| 字段 | 数据类型 | 缺失数量 | 缺失比例 |
|---|---|---:|---:|
| Unnamed: 0 | int64 | 0 | 0.00% |
| author_id | object | 0 | 0.00% |
| rating | int64 | 0 | 0.00% |
| is_recommended | float64 | 8,896 | 7.46% |
| helpfulness | float64 | 52,007 | 43.59% |
| total_feedback_count | int64 | 0 | 0.00% |
| total_neg_feedback_count | int64 | 0 | 0.00% |
| total_pos_feedback_count | int64 | 0 | 0.00% |
| submission_time | str | 0 | 0.00% |
| review_text | str | 89 | 0.07% |
| review_title | str | 35,556 | 29.80% |
| skin_tone | str | 15,248 | 12.78% |
| eye_color | str | 14,663 | 12.29% |
| skin_type | str | 7,605 | 6.37% |
| hair_color | str | 20,557 | 17.23% |
| product_id | str | 0 | 0.00% |
| product_name | str | 0 | 0.00% |
| brand_name | str | 0 | 0.00% |
| price_usd | float64 | 0 | 0.00% |

### 重复记录检查

- 数据块内部重复行数：0
- 注意：尚未检测跨数据块重复行。

### 产品 ID 关联检查

- 评论产品 ID 数量：119,317
- 匹配产品 ID 数量：119,317
- 匹配率：100.00%

---

注：字段类型取自首批数据；重复行统计仅覆盖各数据块内部，不代表全文件全局去重结果。