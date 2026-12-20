from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from backend.core.log_core import ExecutionLogger
from backend.domain.models import DomainPack, DomainStageGuide, StageCode


def _make_stage_guides(
    plan_focus: str,
    plan_tasks: Tuple[str, ...],
    analysis_focus: str,
    analysis_tasks: Tuple[str, ...],
    design_focus: str,
    design_tasks: Tuple[str, ...],
    build_focus: str,
    build_tasks: Tuple[str, ...],
    test_focus: str,
    test_tasks: Tuple[str, ...],
    deploy_focus: str,
    deploy_tasks: Tuple[str, ...],
) -> Dict[StageCode, DomainStageGuide]:
    return {
        StageCode.P01_PLAN: DomainStageGuide(
            focus=plan_focus,
            key_tasks=plan_tasks,
            forbidden_notes=(
                "상세 DB 스키마 확정이나 소스 코드 구현으로 앞서 넘어가지 않는다.",
                "승인되지 않은 외부 유료 인프라·프레임워크 도입을 임의로 확정하지 않는다.",
            ),
            deliverable_points=(
                "프로젝트 개발 취지(Why), 목표(What), 대상 사용자 및 기대 효과",
                "불변 규율(Base) vs 가변 요구사항(도메인·스택·기능) 경계표",
                "1차 MVP 포함 범위와 2차 확장(보류) 범위, 6단계 승인 게이트 체크포인트",
            ),
            verification_points=(
                "목적·배경·MVP 경계·성공 지표가 스텁 없이 설계서 수준으로 작성되어야 한다.",
                "모호한 결정 사항이 일괄 질의 목록에 누락 없이 정리되어야 한다.",
            ),
        ),
        StageCode.P02_ANALYSIS: DomainStageGuide(
            focus=analysis_focus,
            key_tasks=analysis_tasks,
            forbidden_notes=(
                "분석 단계에서 실제 소스 코드나 설정 파일을 수정하지 않는다.",
                "실제 파일·데이터 확인 없이 추측으로 현행 상태나 제약사항을 단정 짓지 않는다.",
            ),
            deliverable_points=(
                "핵심 유스케이스, 입력/출력 데이터 흐름, 도메인 특화 제약 및 리스크 표",
                "예외·경계 시나리오(결측/중복/권한/동시성/장애 폴백) 분석표",
                "설계 착수 전 확정이 필요한 의사결정 질문 목록",
            ),
            verification_points=(
                "요구사항과 현행 자산 간 Gap 및 영향 범위가 사실 기반으로 정리되어야 한다.",
                "사용자 승인 후 PROGRESS.md 포인터를 P03_DESIGN으로 갱신한다.",
            ),
        ),
        StageCode.P03_DESIGN: DomainStageGuide(
            focus=design_focus,
            key_tasks=design_tasks,
            forbidden_notes=(
                "분석 단계에서 합의되지 않은 신규 기능이나 임의 기술 스택을 무단 추가하지 않는다.",
                "설계 승인 전 본 구현 코드 작성으로 바로 넘어가지 않는다.",
            ),
            deliverable_points=(
                "계층별 컴포넌트/디렉토리 아키텍처 및 책임 경계 정의서",
                "데이터 모델·JSON 호환 스키마·API 입출력 계약 및 오류 코드 표준",
                "상태 전이 다이어그램, 장애 폴백 전략, 소단위 구현 순서 및 SW공학 4대 테스트 매핑",
            ),
            verification_points=(
                "구현자가 추측 없이 코딩할 수 있도록 파일 목록·인터페이스·에러 정책이 명확해야 한다.",
                "사용자 명시적 승인 후 PROGRESS.md 포인터를 P04_BUILD로 갱신한다.",
            ),
        ),
        StageCode.P04_BUILD: DomainStageGuide(
            focus=build_focus,
            key_tasks=build_tasks,
            forbidden_notes=(
                "승인된 설계 범위를 벗어난 대규모 리팩터링이나 무관한 파일 삭제를 금지한다.",
                "단위 테스트 실행 및 통과 확인 없이 구현 완료로 보고하지 않는다.",
                "API 키, 비밀번호, .env 민감 정보를 코드나 로그에 하드코딩·노출하지 않는다.",
            ),
            deliverable_points=(
                "소단위 변경/신규 생성 파일 목록 및 모듈별 구현 상세",
                "예외 처리·로그 기록·장애 폴백 경로 검증 결과",
                "로컬 환경 실행 결과, 테스트 통과 로그 및 소단위 Git 커밋 이력",
            ),
            verification_points=(
                "로컬 가상환경에서 오류 없이 기동·실행되고 기존 회귀 테스트가 0건 실패여야 한다.",
                "구현 완료 후 PROGRESS.md 포인터를 P05_TEST로 갱신한다.",
            ),
        ),
        StageCode.P05_TEST: DomainStageGuide(
            focus=test_focus,
            key_tasks=test_tasks,
            forbidden_notes=(
                "실패한 테스트를 무시하거나 Assertion을 임의로 약화시켜 통과 처리하지 않는다.",
                "직접 실행하지 않은 테스트를 통과할 것으로 추측해 보고하지 않는다.",
            ),
            deliverable_points=(
                "테스트 실행 환경, 실행 명령어 및 전체 Pass/Fail 요약",
                "SW공학 4대 테스트 기법(EP, BVA, ST/DT, Error Guessing) 상세 케이스표와 결과",
                "장애 폴백·동시성·보안 점검 결과 및 잔여 리스크 검토 요청",
            ),
            verification_points=(
                "기존 + 신규 SW공학 4대 기법 테스트 전 항목 통과(실패 0건)를 검증한다.",
                "사용자 승인 후 PROGRESS.md 포인터를 P06_DEPLOY로 갱신한다.",
            ),
        ),
        StageCode.P06_DEPLOY: DomainStageGuide(
            focus=deploy_focus,
            key_tasks=deploy_tasks,
            forbidden_notes=(
                "사용자 최종 배포 승인 없이 운영 반영이나 강제 덮어쓰기를 실행하지 않는다.",
                "민감 정보(.env, 토큰, DB 자격증명)나 임시 산출물을 커밋·배포 패키지에 포함하지 않는다.",
            ),
            deliverable_points=(
                "배포 전 환경·의존성·안전 설치 4대 원칙·보안 체크리스트",
                "서비스 기동·헬스체크 절차 및 장애 발생 시 롤백(Git 복원/DB 백업 복구) 런북",
                "최종 배포 반영 결과 및 사후 모니터링 지표",
            ),
            verification_points=(
                "보안·안전 설치 4원칙·헬스체크·핵심 E2E 시나리오 전 항목이 통과되어야 한다.",
                "최종 상태를 PROGRESS.md에 반영하고 릴리즈 커밋을 남긴다.",
            ),
        ),
    }


DOMAIN_PACKS: Dict[str, DomainPack] = {
    "web_app": DomainPack(
        key="web_app",
        name="웹·모바일 서비스 (Web / App)",
        summary="사용자 요청을 실시간으로 처리하고 웹/모바일 UI와 REST API, 알림·상태 관리를 제공하는 서비스 도메인",
        default_tech_stack="FastAPI + Python + SQLite/PostgreSQL(JSONB) + HTML/JS Web UI (Flutter 확장)",
        default_purpose="웹과 모바일 클라이언트에서 실시간 조회·입력·알림 및 상태 관리가 가능한 안정적인 서비스 구축",
        default_background="사용자 접점이 웹/모바일로 다변화됨에 따라 일관된 API 계약, CORS·인증 보안, 중복 요청 방지 및 장애 복구 체계가 필수적이다.",
        default_target_users="웹·모바일 최종 사용자 및 서비스 운영 관리자",
        architecture_components=(
            "프론트엔드 웹 UI (`frontend/web`) 및 모바일 확장 클라이언트",
            "FastAPI REST API 라우터·CORS·정적 파일 서빙 (`backend/api`)",
            "도메인 비즈니스 서비스 및 검증·알림/상태 로직 (`backend/domain`)",
            "SQLite/PostgreSQL(JSONB) 호환 저장소·파일 폴백·실행 로거 (`backend/core`)",
        ),
        default_constraints=(
            "API 응답 스키마와 오류 코드(400/404/409/500)를 일관된 JSON 형식으로 표준화한다.",
            "CORS 정책과 XSS 방어(HTML 이스케이프)를 기본 보안 요구사항으로 적용한다.",
            "동시 사용자 요청 시 `(user_id, topic)` 단위 격리와 중복 발송·중복 저장 방지를 보장한다.",
        ),
        default_requirements=(
            "헬스체크(`/health`) 및 OpenAPI 문서(`/docs`) 기본 제공",
            "사용자 입력 검증, 상태 조회, 결과 미리보기 및 파일 내보내기 기능 제공",
            "외부 연동 또는 저장소 장애 시 로그 기록 및 폴백 복구 경로 유지",
        ),
        base_test_cases=(
            "웹/API 핵심 CRUD 및 필수 필드 유효성 검증",
            "동시 사용자 세션 격리 및 중복 요청 멱등성 검증",
            "CORS 헤더, XSS 특수문자 이스케이프 및 오류 응답 표준 검증",
        ),
        sw_test_focus={
            "EP": (
                "유효 파티션: 정상 사용자 입력, 등록 도메인/옵션, 정상 API 페이로드",
                "무효 파티션: 필수값 누락, 허용되지 않은 포맷, 미존재 리소스 ID 요청",
            ),
            "BVA": (
                "문자열 0자/1자/최대 길이 경계, 페이지네이션 0건/1건/최대 건수 경계",
                "첫 단계(P01) 및 최종 단계(P06) 경계 상태 전이 및 반복 호출 한계 검증",
            ),
            "ST_DT": (
                "사용자 요청 → 생성 → 검토 → 승인/반려 → 재승인 상태 머신 전이 검증",
                "권한/입력 조합 × 옵션(REPLACE/APPEND) 결정 테이블별 응답 일관성 검증",
            ),
            "EG": (
                "동시 다중 클라이언트 쓰기 충돌, 네트워크/DB 일시 장애 폴백, XSS 스크립트 주입 시도",
                "중복 클릭에 의한 중복 푸시/중복 저장 및 비정상 JSON 타입 입력 방어",
            ),
        },
        stage_guides=_make_stage_guides(
            plan_focus="서비스 사용자 여정, 웹/모바일 MVP 범위, 실시간성·알림·보안 목표 정의",
            plan_tasks=(
                "핵심 사용자 시나리오(입력→처리→조회→알림/내보내기)와 서비스 목표 지표를 정의한다.",
                "웹 MVP 필수 기능과 모바일/외부 푸시 2차 확장 범위를 명확히 분리한다.",
                "CORS, 인증/세션 격리, 장애 폴백 등 비기능 품질 요구사항을 확정한다.",
            ),
            analysis_focus="화면-API 데이터 흐름, 동시성/중복 발송 리스크, 외부 연동 장애 지점 분석",
            analysis_tasks=(
                "프론트엔드 화면 요소와 백엔드 API 엔드포인트 간 요청/응답 계약을 매핑한다.",
                "동일 사용자 중복 요청, 외부 지표/알림 지연, 네트워크 단절 등 예외 시나리오를 도출한다.",
                "기존 코드/DB 스키마 대비 Gap과 보안 취약 지점(XSS, 미검증 입력)을 점검한다.",
            ),
            design_focus="REST API 계약, JSON 호환 DB 스키마, UI 상태 흐름 및 CORS/정적 서빙 설계",
            design_tasks=(
                "FastAPI 라우터, Pydantic 요청/응답 모델, 표준 오류 응답 포맷을 설계한다.",
                "SQLite/PostgreSQL(JSONB) 호환 테이블(`project_id` PK + 유니크 키)과 락 전략을 정의한다.",
                "웹 UI 컴포넌트 구조, 상태 배지/진행 바, 사용자 피드백 흐름을 설계한다.",
            ),
            build_focus="계층 분리 기반 백엔드 API·도메인·저장소 및 정적 웹 UI 소단위 구현",
            build_tasks=(
                "도메인 로직과 API 라우터를 분리 구현하고 입력 검증 및 구조화 로깅을 적용한다.",
                "CORS 미들웨어 및 정적 웹 UI 서빙을 연결하고 XSS 이스케이프를 적용한다.",
                "DB/파일 쓰기 실패 시 폴백 저장 경로가 정상 동작하도록 구현하고 단위 테스트를 통과시킨다.",
            ),
            test_focus="API 통합 테스트, 동시성·중복 방지 검증, 브라우저 E2E 및 SW공학 4대 기법 검증",
            test_tasks=(
                "FastAPI TestClient로 정상·예외·경계·상태 전이 API 통합 테스트를 수행한다.",
                "중복 요청 방지, 다중 사용자 격리, 장애 폴백 파일 생성을 검증한다.",
                "웹 UI에서 생성→조회→승인/반려→내보내기 전체 E2E 시나리오를 검증한다.",
            ),
            deploy_focus="환경변수(.env) 분리, 웹/API 헬스체크, 안전 설치 스크립트 및 롤백 점검",
            deploy_tasks=(
                "운영/로컬 환경변수(`.env`), CORS 허용 오리진, 정적 경로 및 DB 백업 정책을 점검한다.",
                "`scripts/install_env.sh`의 안전 설치 4대 원칙 준수 여부와 `/health`·`/docs` 응답을 확인한다.",
                "장애 발생 시 이전 커밋 복원 및 SQLite/JSON 백업 복구 절차를 검증한다.",
            ),
        ),
        install_checks=(
            ("Git", "command -v git", "git --version", "winget install --id Git.Git -e"),
            ("Python 3", "command -v python3 || command -v python", "python3 --version 2>/dev/null || python --version", "winget install --id Python.Python.3.12 -e"),
            ("FastAPI / Uvicorn (.venv)", "test -x .venv/Scripts/python", ".venv/Scripts/python -c 'import fastapi, uvicorn; print(fastapi.__version__)'", ".venv/Scripts/pip install -r requirements.txt"),
        ),
    ),
    "data_ai": DomainPack(
        key="data_ai",
        name="데이터·AI 분석/예측 (Data / AI)",
        summary="센서·설비·비즈니스 데이터를 수집·정규화하고 상관성 분석, 이상 탐지 및 예측 모델을 서빙하는 도메인",
        default_tech_stack="Python + FastAPI + PyTorch/Scikit-learn + SQLite/PostgreSQL(JSONB)",
        default_purpose="정형/시계열 데이터의 품질 검증·정규화부터 예측·상관성 분석 및 결과 리포트 제공까지 재현 가능한 AI 파이프라인 구축",
        default_background="현장 데이터는 단위 불일치(g/kg 등), 결측치, 이상치, 센서 누락이 빈번하므로 데이터 정합성 검증과 재현 가능한 모델 추론·폴백 설계가 핵심이다.",
        default_target_users="데이터 엔지니어, 품질/설비 분석가 및 AI 모델 운영 담당자",
        architecture_components=(
            "데이터 수집·스키마 검증 및 단위 정규화 전처리 모듈 (`backend/domain/preprocess`)",
            "특징량 추출·상관성 매트릭스·예측/분류 추론 엔진 (`backend/domain/inference`)",
            "추론 API 및 배치 분석 오케스트레이터 (`backend/api`)",
            "실험/예측 결과 JSON 저장소·모델 버전 로깅·폴백 저장소 (`backend/core`)",
        ),
        default_constraints=(
            "입력 단위 정규화(예: g/kg, 타임존) 및 결측치·이상치 처리 규칙을 코드와 문서에 명시한다.",
            "추론 결과는 입력 버전·모델 버전·신뢰도·실행 시각과 함께 재현 가능하게 기록한다.",
            "모델 파일 누락이나 수치 계산 오류(NaN/Inf) 발생 시 안전한 오류 로그 및 폴백 응답을 반환한다.",
        ),
        default_requirements=(
            "데이터 품질 점검(결측률, 이상치 비율, 단위 일관성) 리포트 자동 출력",
            "분류/예측 지표(정밀도·재현율·F1 등) 및 상관성 분석 결과 JSON/HTML 시각화 제공",
            "배치 처리와 단건 추론 API 모두 동일 전처리 파이프라인 공유(학습-서빙 스큐 방지)",
        ),
        base_test_cases=(
            "입력 피처 단위 정규화 및 결측치·이상치 경계값 처리 검증",
            "예측/상관성 산출 결과의 결정론적 재현성 및 NaN/Inf 차단 검증",
            "대량 레코드 배치 처리 및 추론 실패 시 오류 복구·로그 기록 검증",
        ),
        sw_test_focus={
            "EP": (
                "유효 파티션: 정상 범위 수치·단위 데이터, 표준 설비/샘플 배치 입력",
                "무효 파티션: 문자열 혼입 수치, 음수 불가 항목 음수 입력, 미지원 단위 코드",
            ),
            "BVA": (
                "표본 0건/1건/최소 통계 성립 건수/대용량(100대+ 설비) 경계값",
                "결측률 0%/임계치/100%, 극단 이상치(0, 매우 큰 값, NaN/Inf) 경계 검증",
            ),
            "ST_DT": (
                "수집 → 전처리 → 학습/추론 → 검증 → 배포 승인 상태 전이 검증",
                "(결측치 유무 × 단위 변환 필요 여부 × 모델 로드 성공 여부) 결정 테이블 검증",
            ),
            "EG": (
                "0으로 나누기(ZeroDivision), 분산 0 컬럼 상관계수 계산 오류, 손상된 모델 가중치 로드",
                "동시 배치 실행 시 결과 덮어쓰기 충돌 및 메모리/I/O 실패 폴백 검증",
            ),
        },
        stage_guides=_make_stage_guides(
            plan_focus="예측/분석 문제 정의, 데이터 품질 기준, 평가 지표(KPI) 및 MVP 모델 범위 확정",
            plan_tasks=(
                "비즈니스 문제(예: 불량 예측·상관성 분석)를 정량 지표와 허용 오차 기준으로 정의한다.",
                "필수 입력 데이터 소스, 단위/주기, 결측·이상치 허용 기준을 명세한다.",
                "규칙 기반/경량 베이스라인(1차 MVP)과 고도화 딥러닝 모델(2차 확장)을 구분한다.",
            ),
            analysis_focus="데이터 스키마·단위 불일치·결측/이상치 패턴 및 학습-서빙 불일치 리스크 분석",
            analysis_tasks=(
                "입력 데이터 컬럼별 자료형, 단위(g/kg 등), 결측률, 이상치 분포와 정제 규칙을 분석한다.",
                "특징량 간 상관성 및 타깃 불균형(양품 vs 불량) 리스크와 대응 전략을 정리한다.",
                "배치/실시간 추론 지연, NaN 전파, 모델 버전 불일치 등 장애 요인을 도출한다.",
            ),
            design_focus="전처리-추론-평가 파이프라인 아키텍처, 결과 JSON 스키마 및 모델 버전 관리 설계",
            design_tasks=(
                "학습과 서빙이 공유하는 전처리·정규화 인터페이스와 추론기 추상 클래스를 설계한다.",
                "예측 결과, 상관성 매트릭스, 품질 경고를 저장하는 JSON 호환 스키마를 정의한다.",
                "수치 오류(NaN/Inf)·모델 로드 실패 시 폴백 전략과 SW공학 4대 테스트 계획을 매핑한다.",
            ),
            build_focus="전처리·정규화, 베이스라인 추론/상관성 계산, API 및 결과 리포트 소단위 구현",
            build_tasks=(
                "단위 정규화 및 결측/이상치 방어 로직을 순수 도메인 모듈로 구현한다.",
                "추론/상관성 엔진을 확장 가능한 인터페이스(`ModelRunner`/`ContentGenerator` 패턴)로 구현한다.",
                "실행 로그·메타데이터 기록과 실패 시 폴백 복구를 구현하고 단위 테스트를 통과시킨다.",
            ),
            test_focus="수치 경계·결측·단위 변환·NaN 방어 및 재현성 중심 SW공학 4대 기법 검증",
            test_tasks=(
                "유효/무효 데이터 파티션과 결측·극단값 경계 테스트를 자동화해 검증한다.",
                "분산 0, 표본 부족, 모델 오류 등 오류 추정 시나리오에서 크래시 없이 복구됨을 확인한다.",
                "동일 입력 반복 실행 시 결정론적 결과 및 JSON 저장/로그 일관성을 검증한다.",
            ),
            deploy_focus="모델/데이터 버전 고정, 환경 재현성, 안전 설치 4원칙 및 추론 모니터링 점검",
            deploy_tasks=(
                "의존성 버전(`requirements.txt`), 모델 아티팩트 경로, `.env` 설정 분리를 점검한다.",
                "안전 설치 스크립트 4대 원칙과 배치/API 헬스체크 및 추론 지연 기준을 확인한다.",
                "성능 저하·데이터 드리프트 감지 시 이전 안정 모델/커밋으로 롤백하는 절차를 확정한다.",
            ),
        ),
        install_checks=(
            ("Git", "command -v git", "git --version", "winget install --id Git.Git -e"),
            ("Python 3", "command -v python3 || command -v python", "python3 --version 2>/dev/null || python --version", "winget install --id Python.Python.3.12 -e"),
            ("Pytest / Data Runtime (.venv)", "test -x .venv/Scripts/python", ".venv/Scripts/python --version", ".venv/Scripts/pip install -r requirements.txt"),
        ),
    ),
    "workflow_automation": DomainPack(
        key="workflow_automation",
        name="워크플로우·문서 자동화 (Workflow Automation)",
        summary="표준 규율(Base)과 도메인 프리셋, 가변 입력을 병합해 문서·카드·승인 파이프라인을 자동 생성·통제하는 도메인",
        default_tech_stack="Python + FastAPI + SQLite/PostgreSQL(JSONB) + HTML/JS Web UI",
        default_purpose="반복되는 기획·분석·설계·구현·테스트·배포 문서와 승인 게이트를 범용 템플릿과 병합 엔진으로 자동화",
        default_background="프로젝트마다 규율이 흔들리고 대화창 의존으로 컨텍스트가 유실되는 문제를 해결하기 위해, 로컬 파일 기반 단일 진실원천과 단계 승인 통제가 필요하다.",
        default_target_users="개발 리드, 아키텍트, AI 코딩 에이전트 활용 개발자 및 PM",
        architecture_components=(
            "3계층 병합 엔진 (`Base` 불변 + `Domain Pack` + `User Input` REPLACE/APPEND)",
            "확장형 콘텐츠 생성기 (`ContentGenerator` ABC / `Template` MVP / `LLM` 슬롯)",
            "단계별 승인 게이트 상태 머신 (`P00_INIT`~`P06_DEPLOY`) 및 `PROGRESS.md` 자동 갱신기",
            "REST API·ZIP 내보내기·웹 미리보기 UI 및 장애 폴백 저장소",
        ),
        default_constraints=(
            "모든 생성 산출물은 스텁이 아닌 설계서 수준(6개 표준 섹션, 안전 설치 4원칙, SW공학 4대 테스트)을 충족한다.",
            "직전 단계 미승인 시 다음 단계로 건너뛸 수 없도록 백엔드 상태 머신에서 강제 차단한다.",
            "생성된 타깃 프로젝트의 모든 작업은 전역 카드(`AGENTS.md`)→상태 카드(`PROGRESS.md`)→현재 단계 카드 선행 열람 규율을 따른다.",
        ),
        default_requirements=(
            "미등록 도메인 입력 시 `general` 프리셋으로 자동 폴백하고 `WARN` 로그 기록",
            "`REPLACE` 변경 이력(`[변경 이력: 기존값 -> 신규값]`) 기록 및 `APPEND` 중복·공백 제거",
            "`.md`와 `.html` 동시 생성 및 전체 번들 ZIP 다운로드 지원",
        ),
        base_test_cases=(
            "3계층 병합 규칙(스택 고정 재사용, REPLACE 이력, APPEND 중복 제거) 검증",
            "미등록 도메인 입력 시 general 폴백 및 WARN 로그 검증",
            "P00~P06 순차 승인, 미승인 건너뛰기 차단, 반려 후 재승인 상태 전이 검증",
        ),
        sw_test_focus={
            "EP": (
                "유효 파티션: 등록 도메인 4종, 정상 REPLACE/APPEND, 스택 고정 재사용 입력",
                "무효 파티션: 빈 주제, 미등록 도메인(general 폴백), 잘못된 단계 코드",
            ),
            "BVA": (
                "주제 1자/255자+ 경계, APPEND 0건/1건/다건, 동일 항목 반복 중복 입력",
                "P01(최초) 및 P06(최종) 승인 경계 전이 및 REPLACE 빈 값 경계 검증",
            ),
            "ST_DT": (
                "P00_INIT → P01_PLAN → ... → P06_DEPLOY 순차 승인 및 반려(REJECTED) 재진입 전이",
                "(도메인 등록 여부 × REPLACE 값 유무 × APPEND 중복 여부) 결정 테이블 전수 검증",
            ),
            "EG": (
                "동일 (user_id, topic) 동시 요청 쓰기 충돌, 파일 쓰기 실패(.recovered) 및 DB 폴백 복구",
                "생성 문서 내 필수 섹션 누락(Stub) 검출, HTML 특수문자 주입 XSS 방어 검증",
            ),
        },
        stage_guides=_make_stage_guides(
            plan_focus="불변 규율 vs 가변 도메인 경계, 표준 문서 세트 규격 및 이중 승인 게이트 정의",
            plan_tasks=(
                "자동화 대상 단계(P01~P06)와 각 단계가 산출할 표준 문서·승인 게이트를 정의한다.",
                "템플릿 결정론적 MVP 엔진과 향후 LLM 확장 인터페이스의 경계를 명확히 한다.",
                "전역 카드(`AGENTS.md`)·상태 카드(`PROGRESS.md`)·단계 카드 선행 열람 루프를 고정한다.",
            ),
            analysis_focus="3계층 병합 충돌 규칙, 상태 전이 제약, 스텁 방지 기준 및 동시성 리스크 분석",
            analysis_tasks=(
                "Base·Domain Pack·User Input 간 우선순위와 `REPLACE`/`APPEND` 충돌 해결 규칙을 분석한다.",
                "미등록 도메인, 빈 입력, 중복 누적, 미승인 단계 점프 등 예외 케이스를 도출한다.",
                "다중 사용자 동시 생성·승인 시 파일/DB 정합성 유지 전략을 검토한다.",
            ),
            design_focus="병합 엔진, ContentGenerator 확장 슬롯, 상태 머신 및 ZIP 패키징 인터페이스 설계",
            design_tasks=(
                "`DomainPack`, `MergeEngine`, `ContentGenerator` 추상화 및 HTML 렌더러 구조를 설계한다.",
                "`project_id` PK + `(user_id, topic)` 유니크 키 기반 상태 저장 및 API 5종 계약을 정의한다.",
                "`PROGRESS.md` 자동 갱신 포맷과 SW공학 4대 테스트 매핑을 상세 설계한다.",
            ),
            build_focus="도메인 병합·문서 생성 엔진, 승인 게이트 API, 웹 UI 및 폴백 체계 소단위 구현",
            build_tasks=(
                "설계서 수준 6개 표준 섹션과 안전 설치 4원칙이 반영된 생성기를 구현한다.",
                "미승인 우회 차단 상태 머신과 `PROGRESS.md` 동기화, ZIP 내보내기를 구현한다.",
                "각 소단위마다 `pytest tests -q` 회귀 통과 후 소단위 커밋을 수행한다.",
            ),
            test_focus="결정 테이블, 상태 머신 전이, 스텁 검증 및 동시성·폴백 SW공학 4대 기법 검증",
            test_tasks=(
                "도메인×REPLACE×APPEND 결정 테이블과 경계값(0/1/다건, 공백, 중복)을 전수 검증한다.",
                "생성된 모든 카드에 6개 표준 섹션과 05_TEST 4대 기법, SKILL 안전 설치 4원칙 존재를 확인한다.",
                "미승인 건너뛰기 차단, 반려 후 재승인, ZIP 무결성 및 폴백 로그를 검증한다.",
            ),
            deploy_focus="안전 설치 4대 원칙, 환경 설정 분리, 문서 품질 회귀 점검 및 롤백 절차 확정",
            deploy_tasks=(
                "`.env` 분리, `outputs/` 임시 파일 Git 제외, API 민감 정보 로그 미노출을 점검한다.",
                "`scripts/install_env.sh` 4대 원칙 준수 및 서버 기동(`/health`, 웹 UI E2E)을 확인한다.",
                "배포 실패 시 이전 안정 커밋 복원 및 DB 백업 복구 체크리스트를 완료한다.",
            ),
        ),
        install_checks=(
            ("Git", "command -v git", "git --version", "winget install --id Git.Git -e"),
            ("Python 3", "command -v python3 || command -v python", "python3 --version 2>/dev/null || python --version", "winget install --id Python.Python.3.12 -e"),
            ("Pytest / FastAPI (.venv)", "test -x .venv/Scripts/python", ".venv/Scripts/python -c 'import fastapi, pytest; print(fastapi.__version__)'", ".venv/Scripts/pip install -r requirements.txt"),
        ),
    ),
    "general": DomainPack(
        key="general",
        name="범용 소프트웨어 (General)",
        summary="특정 도메인 프리셋에 해당하지 않거나 신규 주제를 빠르게 표준 6단계 개발 규율로 시작할 때 사용하는 범용 폴백 프리셋",
        default_tech_stack="Python + FastAPI + SQLite(JSON 호환) + HTML/JS",
        default_purpose="명확한 요구사항 정의, 계층 분리 설계, 단계별 승인 게이트 및 체계적 검증을 통해 안정적인 소프트웨어 구축",
        default_background="새로운 주제나 미등록 도메인 프로젝트에서도 동일한 품질 규율(No Stubs, 승인 게이트, SW공학 4대 테스트, 안전 설치 4원칙)을 즉시 적용할 수 있어야 한다.",
        default_target_users="프로젝트 기획자, 개발자 및 운영 담당자",
        architecture_components=(
            "코어 인프라 계층 (`backend/core`: 설정, 저장소, 파일 I/O 폴백, 로깅)",
            "도메인 비즈니스 계층 (`backend/domain`: 핵심 규칙, 검증, 처리 엔진)",
            "인터페이스·API 계층 (`backend/api`: 요청 검증, 상태 제어, 응답 직렬화)",
            "사용자 프론트엔드 계층 (`frontend/web`: 입력, 조회, 승인 및 결과 확인)",
        ),
        default_constraints=(
            "계층 간 책임 경계를 엄격히 지키고 코어·도메인·API·UI 코드를 혼합하지 않는다.",
            "민감 정보(`.env`, API 키, 비밀번호)는 소스 코드·문서·로그·커밋에 절대 노출하지 않는다.",
            "모든 파일/DB I/O 오류는 로그 기록과 안전한 폴백 복구 경로를 유지한다.",
        ),
        default_requirements=(
            "로컬 환경에서 외부 유료 인프라 없이 즉시 실행·테스트 가능한 MVP 구성",
            "단계별 산출물(`.md` / `.html`)과 `PROGRESS.md` 기반 단일 진실원천 유지",
            "SW공학 4대 기법 기반 자동화 단위·통합 테스트 통과 기준 준수",
        ),
        base_test_cases=(
            "공통 카드 구조 및 필수 6개 섹션 생성 무결성 검증",
            "가변 입력(REPLACE/APPEND) 병합 규칙 및 변경 이력 검증",
            "예외 입력 방어 및 I/O 장애 폴백 로그 검증",
        ),
        sw_test_focus={
            "EP": (
                "유효 파티션: 정상 필수 입력, 기본 스택 유지, 정상 REPLACE/APPEND 입력",
                "무효 파티션: 빈 필수 필드, 잘못된 타입/열거값, 허용 범위 초과 입력",
            ),
            "BVA": (
                "빈 문자열/1자/최대 길이 입력, 목록 항목 0건/1건/다건 경계",
                "초기 상태(P00/P01) 및 최종 상태(P06) 경계 동작 검증",
            ),
            "ST_DT": (
                "단계별 순차 승인, 미승인 단계 접근 차단, 반려 후 재진행 상태 전이 검증",
                "입력 조건 조합(기본값 vs REPLACE vs APPEND)별 결과 결정 테이블 검증",
            ),
            "EG": (
                "특수문자/HTML 태그 입력, None/결측 구조, 동시 쓰기 충돌 및 파일/DB I/O 장애 폴백",
                "산출물 필수 섹션 누락(스텁 생성) 및 민감 정보 노출 여부 검증",
            ),
        },
        stage_guides=_make_stage_guides(
            plan_focus="문제 정의, 핵심 목표, 불변/가변 경계 및 1차 MVP 범위 수립",
            plan_tasks=(
                "프로젝트의 목적(Why), 해결 대상 문제, 목표 사용자와 성공 기준을 구체화한다.",
                "불변 개발 규율과 프로젝트 특화 가변 요구사항을 구분하고 MVP 범위를 확정한다.",
                "6단계 완료 기준과 검토 시점 승인 체크포인트를 정의한다.",
            ),
            analysis_focus="요구사항 분해, 현행 자산 Gap, 예외·경계 케이스 및 기술 리스크 도출",
            analysis_tasks=(
                "핵심 기능과 비기능 요구사항(성능, 보안, 복구)을 상세 분해한다.",
                "빈 입력, 중복 처리, 동시성, 외부 장애 등 엣지 케이스와 리스크를 정리한다.",
                "설계 전 확정이 필요한 의사결정 사항을 일괄 질문으로 정리한다.",
            ),
            design_focus="모듈/계층 구조, 데이터 스키마, 인터페이스 계약 및 소단위 구현 계획 설계",
            design_tasks=(
                "코어·도메인·API·UI 계층 경계와 파일별 책임을 명확히 설계한다.",
                "데이터 모델, 상태 전이 규칙, 오류 처리·폴백 흐름을 문서화한다.",
                "소단위 구현 순서와 SW공학 4대 기법 테스트 매핑을 확정한다.",
            ),
            build_focus="승인된 설계 범위 내 소단위 구현, 회귀 검증 및 Git 커밋",
            build_tasks=(
                "가상환경(`.venv`)과 필수 파일 경로를 사전 점검한 뒤 소단위로 구현한다.",
                "오류 로깅과 폴백 경로를 유지하며 계층 경계를 준수해 코드를 작성한다.",
                "단위 완료마다 테스트를 실행하고 `PROGRESS.md` 갱신 및 소단위 커밋을 수행한다.",
            ),
            test_focus="SW공학 4대 테스트 기법 전수 적용 및 회귀·예외·복구 검증",
            test_tasks=(
                "동등 분할·경계값 분석·상태 전이/결정 테이블·오류 추정 테스트 케이스를 실행한다.",
                "모든 실패를 0건으로 해소하고 장애 폴백과 보안 기준을 검증한다.",
                "테스트 리포트 작성 후 사용자 승인을 요청한다.",
            ),
            deploy_focus="배포 전 보안·환경·안전 설치 4원칙 점검 및 롤백 절차 검증",
            deploy_tasks=(
                "환경변수(`.env`) 분리, 의존성 정합성, 민감 정보 미노출을 최종 점검한다.",
                "안전 설치 스크립트 4대 원칙과 서비스 기동/헬스체크를 검증한다.",
                "장애 시 롤백 절차를 문서화하고 최종 승인 후 릴리즈를 마무리한다.",
            ),
        ),
        install_checks=(
            ("Git", "command -v git", "git --version", "winget install --id Git.Git -e"),
            ("Python 3", "command -v python3 || command -v python", "python3 --version 2>/dev/null || python --version", "winget install --id Python.Python.3.12 -e"),
            ("Python .venv", "test -x .venv/Scripts/python", ".venv/Scripts/python --version", ".venv/Scripts/pip install -r requirements.txt"),
        ),
    ),
}

PRESET_SAMPLES: List[Dict[str, Any]] = [
    {
        "code": "TOPIC_01_ECON_PUSH",
        "user_id": "user_01",
        "domain": "web_app",
        "topic": "경제 선행지수 웹·모바일 푸시",
        "purpose": "국내외 주요 경제 선행지수 발표 시점을 감지해 웹과 모바일로 지연·중복 없이 실시간 푸시 알림을 제공한다.",
        "background": "경제 지표 발표 지연, 결측치, 동일 이벤트 중복 푸시 발송으로 인해 투자자·분석가의 의사결정 신뢰도가 저하되는 문제를 해결한다.",
        "target_users": "개인·기관 투자자 및 매크로 리서치 담당자",
        "base_stack": "FastAPI + Flutter + PostgreSQL(JSONB)",
        "overrides": {
            "tech_stack": {
                "mode": "REPLACE",
                "value": "Flutter + FastAPI + PostgreSQL(JSONB) + WebPush/FCM",
            }
        },
        "appends": {
            "test_cases": [
                {"value": "선행지수 발표 지연/결측치 경계값 검증"},
                {"value": "웹·모바일 푸시 중복 발송 방지 검증"},
                {"value": "웹·모바일 푸시 중복 발송 방지 검증"},
            ],
            "constraints": [
                {"value": "동일 지표 발표 회차당 사용자별 푸시는 최대 1회만 발송한다."},
            ],
        },
    },
    {
        "code": "TOPIC_02_WORKFLOW_GEN",
        "user_id": "user_02",
        "domain": "workflow_automation",
        "topic": "워크플로우 도메인별 자동 작성 시스템",
        "purpose": "주제·목적·배경·도메인 입력만으로 설계서 수준의 6단계 표준 카드 세트와 승인 게이트를 자동 생성한다.",
        "background": "프로젝트마다 개발 문서 품질 편차와 스텁 양산, 미승인 무단 구현이 반복되는 문제를 범용 3계층 병합 엔진으로 표준화한다.",
        "target_users": "AI 에이전트 협업 개발팀, 아키텍트 및 PM",
        "base_stack": "FastAPI + Next.js + Flutter + PostgreSQL(JSONB)",
        "overrides": {
            "tech_stack": {
                "mode": "REPLACE",
                "value": "Next.js + Flutter + FastAPI + PostgreSQL(JSONB)",
            }
        },
        "appends": {
            "test_cases": [
                {"value": "미등록 도메인 입력 시 기본 템플릿 폴백 검증"},
                {"value": "웹/모바일 동시 주제 입력 세션 격리 검증"},
            ],
            "requirements": [
                {"value": "생성 산출물 전체(.md/.html) ZIP 일괄 다운로드 지원"},
            ],
        },
    },
    {
        "code": "TOPIC_03_EQUIPMENT_AI",
        "user_id": "user_03",
        "domain": "data_ai",
        "topic": "장비 100대 불량 예측·상관성 분석 AI",
        "purpose": "제조 장비 100대의 투입 재료·공정 센서 데이터를 정규화해 불량 발생을 사전 예측하고 재료 간 상관성 매트릭스를 산출한다.",
        "background": "설비별 투입 재료 단위(g/kg) 혼재와 센서 결측/이상치로 인해 불량 원인 추적과 조기 경보가 지연되는 현장 문제를 해결한다.",
        "target_users": "스마트팩토리 품질 관리자, 설비 엔지니어 및 AI 분석가",
        "base_stack": "FastAPI + Python + PyTorch + PostgreSQL(JSONB)",
        "overrides": {
            "tech_stack": {
                "mode": "REPLACE",
                "value": "Python + PyTorch + FastAPI + PostgreSQL(JSONB)",
            }
        },
        "appends": {
            "test_cases": [
                {"value": "장비 100대 투입 재료 단위(g/kg) 정규화 및 결측/이상치 경계값 검증"},
                {"value": "양품/불량 분류 및 재료 상관성 매트릭스 산출 오류 복구 검증"},
            ],
            "constraints": [
                {"value": "모든 투입 재료 중량 데이터는 추론 전 표준 SI 단위(g)로 정규화한다."},
            ],
        },
    },
]


def list_domain_packs() -> List[Dict[str, Any]]:
    return [
        {
            "key": pack.key,
            "name": pack.name,
            "summary": pack.summary,
            "default_tech_stack": pack.default_tech_stack,
        }
        for pack in DOMAIN_PACKS.values()
    ]


def resolve_domain_pack(
    domain_key: Optional[str],
    logger: Optional[ExecutionLogger] = None,
) -> Tuple[DomainPack, bool]:
    """
    도메인 키로 DomainPack을 조회한다.
    - 등록 도메인: 해당 DomainPack 반환 (fallback_used=False)
    - 빈 값/미지정: general 반환 (fallback_used=False, INFO)
    - 미등록 도메인: general 폴백 반환 (fallback_used=True, WARN 로그)
    """
    normalized = (domain_key or "").strip().lower()
    if not normalized:
        if logger:
            logger.write("INFO", "도메인 미지정: 기본 도메인 팩(general) 적용")
        return DOMAIN_PACKS["general"], False

    if normalized in DOMAIN_PACKS:
        if logger:
            logger.write("INFO", f"도메인 팩 로드 완료: {normalized}")
        return DOMAIN_PACKS[normalized], False

    if logger:
        logger.write("WARN", f"미등록 도메인('{domain_key}') 입력: 'general' 프리셋으로 폴백 적용")
    return DOMAIN_PACKS["general"], True
