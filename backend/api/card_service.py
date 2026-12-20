import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List

from backend.core.db_core import JsonStorageCore
from backend.core.file_core import write_text_with_fallback
from backend.core.log_core import ExecutionLogger
from backend.domain.card_business import build_merged_card_doc, render_card_html, render_card_markdown

TOPICS_3: List[Dict[str, Any]] = [
    {
        "code": "TOPIC_01_ECON_PUSH",
        "user_id": "user_01",
        "topic": "경제 선행지수 웹·모바일 푸시",
        "base_stack": "FastAPI + Flutter + PostgreSQL(JSONB)",
        "overrides": {"tech_stack": {"mode": "REPLACE", "value": "Flutter + FastAPI + PostgreSQL(JSONB) + WebPush/FCM"}},
        "appends": {
            "test_cases": [
                {"value": "선행지수 발표 지연/결측치 경계값 검증"},
                {"value": "웹·모바일 푸시 중복 발송 방지 검증"},
                {"value": "웹·모바일 푸시 중복 발송 방지 검증"},
            ]
        },
    },
    {
        "code": "TOPIC_02_WORKFLOW_GEN",
        "user_id": "user_02",
        "topic": "워크플로우 도메인별 자동 작성 시스템",
        "base_stack": "FastAPI + Next.js + Flutter + PostgreSQL(JSONB)",
        "overrides": {"tech_stack": {"mode": "REPLACE", "value": "Next.js + Flutter + FastAPI + PostgreSQL(JSONB)"}},
        "appends": {
            "test_cases": [
                {"value": "미등록 도메인 입력 시 기본 템플릿 폴백 검증"},
                {"value": "웹/모바일 동시 주제 입력 세션 격리 검증"},
            ]
        },
    },
    {
        "code": "TOPIC_03_EQUIPMENT_AI",
        "user_id": "user_03",
        "topic": "장비 100대 불량 예측·상관성 분석 AI",
        "base_stack": "FastAPI + Python + PyTorch + PostgreSQL(JSONB)",
        "overrides": {"tech_stack": {"mode": "REPLACE", "value": "Python + PyTorch + FastAPI + PostgreSQL(JSONB)"}},
        "appends": {
            "test_cases": [
                {"value": "장비 100대 투입 재료 단위(g/kg) 정규화 및 결측/이상치 경계값 검증"},
                {"value": "양품/불량 분류 및 재료 상관성 매트릭스 산출 오류 복구 검증"},
            ]
        },
    },
]


async def process_single_card(payload: Dict[str, Any], output_dir: str = "outputs") -> Dict[str, Any]:
    out_root = Path(output_dir)
    logger = ExecutionLogger(out_root / "api_execution.log")
    db = JsonStorageCore(out_root / "md_cards_local.db", logger)
    base_stack = str(payload.get("base_stack") or "FastAPI + Python + PostgreSQL(JSONB)")
    code = str(payload.get("code") or "CUSTOM_TOPIC")

    doc = build_merged_card_doc(base_stack, payload, logger)
    ok, meta = await db.upsert_json_doc(doc, simulate_error=False)
    t_dir = out_root / code
    md_txt = render_card_markdown(code, doc)
    html_txt = render_card_html(doc["topic"], md_txt)
    await asyncio.gather(
        write_text_with_fallback(t_dir / f"{code}.md", md_txt, logger),
        write_text_with_fallback(t_dir / f"{code}.html", html_txt, logger),
    )
    logger.flush()
    return {"ok": ok, "db_meta": meta, "card_doc": doc}


async def execute_batch(output_dir: str = "outputs", simulate_html_error_code: str = "") -> Dict[str, Any]:
    out_root = Path(output_dir)
    logger = ExecutionLogger(out_root / "execution.log")
    db = JsonStorageCore(out_root / "md_cards_local.db", logger)
    logger.write("INFO", "v3 기술 스택 반영 배치 실행 시작")

    async def _process(item: Dict[str, Any]) -> None:
        code = item["code"]
        doc = build_merged_card_doc(item["base_stack"], item, logger)
        await db.upsert_json_doc(doc, simulate_error=False)
        t_dir = out_root / code
        md_txt = render_card_markdown(code, doc)
        html_txt = render_card_html(doc["topic"], md_txt)
        await asyncio.gather(
            write_text_with_fallback(t_dir / f"{code}.md", md_txt, logger, simulate_error=False),
            write_text_with_fallback(t_dir / f"{code}.html", html_txt, logger, simulate_error=(code == simulate_html_error_code)),
        )

    await asyncio.gather(*(_process(t) for t in TOPICS_3))
    logger.write("INFO", "v3 기술 스택 반영 배치 실행 완료")
    log_path = logger.flush()
    return {"output_dir": str(out_root), "log_file": str(log_path)}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(execute_batch()), ensure_ascii=False, indent=2))
