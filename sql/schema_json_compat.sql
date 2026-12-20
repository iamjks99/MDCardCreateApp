-- PostgreSQL (JSONB) 호환 프로젝트 테이블 (Phase 2 표준: project_id PK + (user_id, topic) 유니크 키)
CREATE TABLE IF NOT EXISTS md_projects_pg (
    project_id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    code VARCHAR(128) NOT NULL,
    domain VARCHAR(64) NOT NULL,
    current_stage VARCHAR(32) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    project_doc JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, topic)
);

-- MySQL 8.0+ (JSON) 호환 프로젝트 테이블 (Phase 2 표준: project_id PK + (user_id, topic) 유니크 키)
CREATE TABLE IF NOT EXISTS md_projects_mysql (
    project_id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    code VARCHAR(128) NOT NULL,
    domain VARCHAR(64) NOT NULL,
    current_stage VARCHAR(32) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    project_doc JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_projects_user_topic (user_id, topic)
);

-- 레거시 v3 호환 테이블 (PostgreSQL JSONB)
CREATE TABLE IF NOT EXISTS md_cards_pg (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    card_doc JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, topic)
);

-- 레거시 v3 호환 테이블 (MySQL 8.0+ JSON)
CREATE TABLE IF NOT EXISTS md_cards_mysql (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    card_doc JSON NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_topic (user_id, topic)
);
