-- PostgreSQL (JSONB) 호환 테이블
CREATE TABLE IF NOT EXISTS md_cards_pg (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    card_doc JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, topic)
);

-- MySQL 8.0+ (JSON) 호환 테이블
CREATE TABLE IF NOT EXISTS md_cards_mysql (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    card_doc JSON NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_topic (user_id, topic)
);
