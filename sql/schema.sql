
-- =====================================================
-- GlowTrend Database Schema
-- Version: 1.0
-- Database: PostgreSQL
-- =====================================================

BEGIN;

-- =====================================================
-- 1. 品牌表
-- =====================================================

CREATE TABLE brands (
    brand_id INTEGER PRIMARY KEY,

    brand_name VARCHAR(255) NOT NULL UNIQUE,

    CONSTRAINT chk_brand_name
        CHECK (LENGTH(TRIM(brand_name)) > 0)
);


-- =====================================================
-- 2. 产品表
-- =====================================================

CREATE TABLE products (

    product_id VARCHAR(50) PRIMARY KEY,

    brand_id INTEGER NOT NULL,

    product_name TEXT NOT NULL,

    loves_count BIGINT NOT NULL DEFAULT 0,

    average_rating NUMERIC(6,4),

    source_review_count INTEGER,

    size TEXT,

    variation_type TEXT,

    variation_value TEXT,

    variation_desc TEXT,

    ingredients JSONB,

    price_usd NUMERIC(10,2) NOT NULL,

    value_price_usd NUMERIC(10,2),

    sale_price_usd NUMERIC(10,2),

    limited_edition BOOLEAN NOT NULL DEFAULT FALSE,

    is_new BOOLEAN NOT NULL DEFAULT FALSE,

    online_only BOOLEAN NOT NULL DEFAULT FALSE,

    out_of_stock BOOLEAN NOT NULL DEFAULT FALSE,

    sephora_exclusive BOOLEAN NOT NULL DEFAULT FALSE,

    highlights JSONB,

    primary_category TEXT NOT NULL,

    secondary_category TEXT,

    tertiary_category TEXT,

    child_count INTEGER NOT NULL DEFAULT 0,

    child_max_price NUMERIC(10,2),

    child_min_price NUMERIC(10,2),

    CONSTRAINT fk_products_brand
        FOREIGN KEY (brand_id)
        REFERENCES brands(brand_id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_product_rating
        CHECK (
            average_rating IS NULL
            OR average_rating BETWEEN 1 AND 5
        ),

    CONSTRAINT chk_product_price
        CHECK (price_usd >= 0),

    CONSTRAINT chk_product_loves
        CHECK (loves_count >= 0),

    CONSTRAINT chk_source_review_count
        CHECK (
            source_review_count IS NULL
            OR source_review_count >= 0
        ),

    CONSTRAINT chk_child_count
        CHECK (child_count >= 0),

    CONSTRAINT chk_child_price
        CHECK (
            child_min_price IS NULL
            OR child_max_price IS NULL
            OR child_min_price <= child_max_price
        ),

    CONSTRAINT chk_ingredients_array
        CHECK (
            ingredients IS NULL
            OR jsonb_typeof(ingredients) = 'array'
        ),

    CONSTRAINT chk_highlights_array
        CHECK (
            highlights IS NULL
            OR jsonb_typeof(highlights) = 'array'
        )
);


-- =====================================================
-- 3. 评论表
-- =====================================================

CREATE TABLE reviews (

    review_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    product_id VARCHAR(50) NOT NULL,

    author_id TEXT NOT NULL,

    rating SMALLINT NOT NULL,

    is_recommended BOOLEAN,

    helpfulness NUMERIC(12,9),

    total_feedback_count BIGINT NOT NULL DEFAULT 0,

    total_neg_feedback_count BIGINT NOT NULL DEFAULT 0,

    total_pos_feedback_count BIGINT NOT NULL DEFAULT 0,

    submission_time DATE NOT NULL,

    review_text TEXT,

    review_title TEXT,

    skin_tone TEXT,

    eye_color TEXT,

    skin_type TEXT,

    hair_color TEXT,

    -- 数据来源追踪字段
    source_file TEXT NOT NULL,

    source_row_number BIGINT NOT NULL,

    CONSTRAINT fk_reviews_product
        FOREIGN KEY (product_id)
        REFERENCES products(product_id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_review_rating
        CHECK (rating BETWEEN 1 AND 5),

    CONSTRAINT chk_helpfulness
        CHECK (
            helpfulness IS NULL
            OR helpfulness BETWEEN 0 AND 1
        ),

    CONSTRAINT chk_feedback_count
        CHECK (
            total_feedback_count >= 0
            AND total_neg_feedback_count >= 0
            AND total_pos_feedback_count >= 0
        ),

    CONSTRAINT chk_feedback_sum
        CHECK (
            total_pos_feedback_count
            + total_neg_feedback_count
            = total_feedback_count
        ),

    CONSTRAINT chk_source_row_number
        CHECK (source_row_number > 0)
);


-- =====================================================
-- 4. 创建索引
-- =====================================================

-- 产品表索引
CREATE INDEX idx_products_brand_id
    ON products(brand_id);

CREATE INDEX idx_products_category
    ON products(primary_category);

CREATE INDEX idx_products_rating
    ON products(average_rating DESC);


-- 评论表索引
CREATE INDEX idx_reviews_product_id
    ON reviews(product_id);

CREATE INDEX idx_reviews_submission_time
    ON reviews(submission_time);

CREATE INDEX idx_reviews_product_rating
    ON reviews(product_id, rating);

CREATE INDEX idx_reviews_skin_type
    ON reviews(skin_type);


-- =====================================================
-- 5. 创建产品评论统计视图
-- =====================================================

CREATE OR REPLACE VIEW product_review_stats AS

SELECT

    p.product_id,

    p.source_review_count,

    COUNT(r.review_id) AS actual_review_count,

    ROUND(AVG(r.rating)::NUMERIC, 4)
        AS actual_average_rating,

    COUNT(*) FILTER (
        WHERE r.is_recommended IS TRUE
    ) AS recommended_count,

    COUNT(*) FILTER (
        WHERE r.is_recommended IS FALSE
    ) AS not_recommended_count,

    COUNT(r.is_recommended)
        AS recommendation_response_count,

    CASE
        WHEN COUNT(r.is_recommended) > 0
        THEN ROUND(
            100.0
            * COUNT(*) FILTER (
                WHERE r.is_recommended IS TRUE
            )
            / COUNT(r.is_recommended),
            2
        )
        ELSE NULL
    END AS recommendation_rate_pct

FROM products p

LEFT JOIN reviews r
    ON p.product_id = r.product_id

GROUP BY
    p.product_id,
    p.source_review_count;


COMMIT;
