# GlowTrend 数据结构画像

本报告用于数据库设计前的字段确认。

## 产品数据

- 总记录数：8,494
- 字段数量：27

| 字段 | 缺失数量 | 缺失比例 | 示例值 |
|---|---:|---:|---|
| product_id | 0 | 0.00% | P473662；P473668；P473671 |
| product_name | 0 | 0.00% | Fragrance Discovery Set；La Habana Eau de Parfum；Rainbow Bar Eau de Parfum |
| brand_id | 0 | 0.00% | 6342；6471；6485 |
| brand_name | 0 | 0.00% | 19-69；54 Thrones；ABBOTT |
| loves_count | 0 | 0.00% | 3253；3827；6320 |
| rating | 278 | 3.27% | 3.6364；4.1538；4.25 |
| reviews | 278 | 3.27% | 11；13；16 |
| size | 1,631 | 19.20% | 0.25 oz/ 7.5 mL；3.4 oz/ 100 mL；6 oz / 180 mL |
| variation_type | 1,444 | 17.00% | Scent；Size；Size + Concentration + Formulation |
| variation_value | 1,598 | 18.81% | 0.25 oz/ 7.5 mL；0.25 oz/ 7.5 mL Eau de Parfum Spray；3.4 oz/ 100 mL |
| variation_desc | 7,244 | 85.28% | for rich skin with yellow undertones；for rich to deep skin tones；rosy-brown |
| ingredients | 945 | 11.13% | ['Alcohol Denat. (SD Alcohol 39C), Parfum (Fragrance) D-Limonene, Ethy...；['Alcohol Denat. (SD Alcohol 39C), Parfum (Fragrance) Ethylhexyl Metho...；['Capri Eau de Parfum:', 'Alcohol Denat. (SD Alcohol 39C), Parfum (Fra... |
| price_usd | 0 | 0.00% | 195；30；35 |
| value_price_usd | 8,043 | 94.69% | 120；42；90 |
| sale_price_usd | 8,224 | 96.82% | 6；82；85.2 |
| limited_edition | 0 | 0.00% | 0；1 |
| new | 0 | 0.00% | 0；1 |
| online_only | 0 | 0.00% | 0；1 |
| out_of_stock | 0 | 0.00% | 0；1 |
| sephora_exclusive | 0 | 0.00% | 0；1 |
| highlights | 2,207 | 25.98% | ['Unisex/ Genderless Scent', 'Layerable Scent', 'Warm &Spicy Scent']；['Unisex/ Genderless Scent', 'Layerable Scent', 'Woody & Earthy Scent'...；['Unisex/ Genderless Scent', 'Warm &Spicy Scent', 'Woody & Earthy Scen... |
| primary_category | 0 | 0.00% | Bath & Body；Fragrance；Mini Size |
| secondary_category | 8 | 0.09% | Body Moisturizers；Value & Gift Sets；Women |
| tertiary_category | 990 | 11.66% | Perfume；Perfume Gift Sets；Rollerballs & Travel Size |
| child_count | 0 | 0.00% | 0；10；2 |
| child_max_price | 5,740 | 67.58% | 38；75；85 |
| child_min_price | 5,740 | 67.58% | 12；29；30 |

## 评论数据（合并五个文件统计）

- 总记录数：1,094,411
- 字段数量：19

| 字段 | 缺失数量 | 缺失比例 | 示例值 |
|---|---:|---:|---|
| Unnamed: 0 | 0 | 0.00% | 0；1；2 |
| author_id | 0 | 0.00% | 不展示文本或用户标识 |
| rating | 0 | 0.00% | 1；4；5 |
| is_recommended | 167,988 | 15.35% | 0.0；1.0 |
| helpfulness | 561,592 | 51.31% | 0.25；0.4444440007209778；1.0 |
| total_feedback_count | 0 | 0.00% | 0；1；2 |
| total_neg_feedback_count | 0 | 0.00% | 0；5；6 |
| total_pos_feedback_count | 0 | 0.00% | 0；1；2 |
| submission_time | 0 | 0.00% | 2023-02-01；2023-03-20；2023-03-21 |
| review_text | 1,444 | 0.13% | 不展示文本或用户标识 |
| review_title | 310,654 | 28.39% | 不展示文本或用户标识 |
| skin_tone | 170,539 | 15.58% | fairLight；light；lightMedium |
| eye_color | 209,628 | 19.15% | blue；brown；hazel |
| skin_type | 111,557 | 10.19% | combination；dry；normal |
| hair_color | 226,768 | 20.72% | black；blonde；brown |
| product_id | 0 | 0.00% | P394639；P420652；P504322 |
| product_name | 0 | 0.00% | Gentle Hydra-Gel Face Cleanser；Lip Sleeping Mask Intense Hydration with Vitamin C；The True Cream Aqua Bomb |
| brand_name | 0 | 0.00% | LANEIGE；NUDESTIX；belif |
| price_usd | 0 | 0.00% | 19.0；24.0；38.0 |

## 数据库设计注意事项

- 原始 CSV 不直接修改。
- product_id 应作为产品关联键候选。
- author_id 不作为公开展示的用户标识。
- Unnamed: 0 暂不作为业务主键。
- 缺失值在数据库中原则上保留为 NULL。
- 字段最终类型需要结合业务含义确认。