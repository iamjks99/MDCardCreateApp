# 기술 스택·설치 프로그램·라이브러리 정리 (v3 코드 반영 기준)
- **프로젝트 루트:** `C:\MyProjectsAI\MDCardCreateApp`
- **Front-end:** 웹(`frontend/web/index.html`, 추후 `Next.js`/`React`), 모바일(`frontend/mobile_flutter/main.dart`, `Flutter`)
- **Back-end:** `Python`, `FastAPI` (`backend/api/main.py`), 비동기(`asyncio`), 공통 코어(`backend/core/`), 도메인 로직(`backend/domain/`)
- **DB:** 운영 목표 `PostgreSQL(JSONB)` / `MySQL 8.0+(JSON)` (`sql/schema_json_compat.sql`), 로컬 즉시 테스트 `SQLite`
- **설치/테스트:** `scripts/install_env.sh`, `requirements.txt` (`fastapi`, `uvicorn`, `pydantic`, `pytest`), `tests/test_architecture.py`
