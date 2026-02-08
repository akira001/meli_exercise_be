# CLAUDE.md

이 파일은 Claude Code (claude.ai/code)가 이 저장소의 코드를 다룰 때 참고하는 가이드입니다.

## 프로젝트 개요

FastAPI 기반 멀티테넌트 피트니스/건강 플랫폼 백엔드 (Python 3.12+). 세 개의 서브 애플리케이션이 각기 다른 포털(모바일 사용자, 기관 관리자, 서비스 제공자 관리자)을 담당합니다.

## 명령어

### 개발 서버 실행
```bash
uvicorn "src.main:app" --host "127.0.0.1" --port "8000"
```

### 의존성 설치
```bash
pip install poetry
poetry self add poetry-plugin-export
pip install uv
poetry export -f requirements.txt --output requirements.txt
poetry run uv pip install -r requirements.txt
```

### 코드 품질 검사 (pre-commit으로 전체 실행)
```bash
pre-commit run --all-files
```

개별 도구 실행:
```bash
black --line-length=130 src/
isort src/
autoflake -r -i --remove-all-unused-imports src/
flake8 src/
```

### Docker
```bash
docker compose up -d --build meli_exercise_be
```

## 아키텍처

### 멀티앱 게이트웨이 (`src/main.py`)
메인 FastAPI 앱이 세 개의 서브 애플리케이션을 마운트하며, 각각 고유한 미들웨어와 라우트를 가집니다:
- **`mobile_app`** → `/`에 마운트 — 모바일 사용자 API (라우트 경로: `/api/meli/`)
- **`agency_app`** → `/api/agency`에 마운트 — 기관 관리자 포털
- **`service_app`** → `/api/service`에 마운트 — 서비스 제공자 관리자 포털

각 서브앱은 `x-api-key` 헤더에서 테넌트 컨텍스트를 추출하는 자체 검증 미들웨어를 가집니다.

### 기능 모듈 패턴 (`src/api/v1/<feature>/`)
각 API 기능은 계층화된 구조를 따릅니다:
- `routes/` — FastAPI 라우터 및 엔드포인트 핸들러
- `schemas/` — Pydantic 요청/응답 모델 (`CamelCaseModel`을 상속하여 snake_case → camelCase 자동 변환)
- `services/` — 비즈니스 로직
- `repository/` — 데이터 접근 계층 (선택적, 일부 모듈은 서비스에서 직접 쿼리)

### 인증 및 권한 (`src/deps/deps.py`, `src/api/auth/`)
- JWT Bearer 토큰 (HS256) + OTP 기반 전화번호 인증
- Redis 기반 세션 검증
- 역할 기반 접근 제어: `Depends(require_permission(Feature.NAME, Action.NAME))`
- 토큰 페이로드를 `CurrentUser`로 디코딩 (user_id, tenant_id, session_id, role, gender)

### 데이터베이스 (`src/core/database.py`, `src/core/models/`)
- SQLAlchemy 2.0+ / PostgreSQL (psycopg2-binary)
- `Depends(get_db)` yield 패턴으로 세션 주입
- 기본 모델 `AuditTable`이 `created_at`/`updated_at` 타임스탬프 제공
- UUID 기본키, `TenantModel`을 통한 멀티테넌트 격리
- Alembic 미사용 — 스키마는 외부에서 관리

### 응답 규약 (`src/core/commons/response_commons.py`)
모든 엔드포인트는 `CommonResponse`를 반환합니다:
```json
{"message": {"description": "...", "code": 200, "details": null}, "data": ..., "success": true, "totalPages": null}
```

### 에러 처리 (`src/core/exception/`)
커스텀 `ApplicationException` 계층 구조로, 각 서브앱별로 글로벌 핸들러가 등록됩니다. 에러 코드는 `ErrorCode` enum, 메시지는 `error_message_commons.py`에 정의되어 있습니다.

### 백그라운드 작업 (`src/scheduler/`)
APScheduler + SQLAlchemy 작업 저장소, ThreadPoolExecutor (워커 20개), Asia/Seoul 타임존. Firebase Admin SDK를 통한 푸시 알림.

### 외부 연동
- **WRS API** (`src/wrs/`) — 외부 서비스와 운동/루틴 동기화
- **AWS S3** (`src/core/configuration/s3_configuration.py`) — 이미지 업로드
- **Redis** (`src/core/configuration/redis_configuration.py`) — 세션 캐시
- **Firebase** (`src/scheduler/config_firebase.py`) — 푸시 알림

## 코드 스타일

- **Black**: 줄 길이 130
- **isort**: 줄 길이 88, multi_line_output=3, trailing comma
- **flake8**: 최대 복잡도 20, 무시 항목 E203/E266/E501/W503/F403/F401/W291
- 모든 Pydantic 모델은 `CamelCaseModel`을 상속하여 camelCase 직렬화 자동 적용
- 상수는 `src/core/constants/`, enum은 `src/core/enums/enums.py`에 집중 관리
- 에러/성공 메시지는 `src/core/commons/`에 정의 (라우트에 하드코딩 금지)

## 주요 환경변수

`src/core/configs.py`의 Pydantic Settings로 관리되며 `.env` 파일에서 로드:
- `POSTGRES_SERVER`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- `SECRET_KEY` (JWT 서명)
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`
- `S3_BUCKET_NAME`, `REGION_BUCKET`
- `FIREBASE_CERTIFICATE`
- `EXTERNAL_API_KEY`, `WRS_CLIENT_KEY`, `WRS_CLIENT_SECRET`
- `ALLOW_ORIGINS` (쉼표 구분 CORS 허용 출처)
- `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAY`

## 기술적 문제점 분석

### CRITICAL — 즉시 수정 필요

#### 1. OTP 인메모리 저장으로 멀티프로세스 환경에서 동작 불가
- **위치**: `src/api/auth/auth.py:70-72`, `src/api/v1/exercise/services/exercise_services.py:54-55`
- **문제**: `otp_store`, `otp_attempts`, `banned_numbers`가 Python 딕셔너리/셋으로 프로세스 메모리에 저장됨
- **영향**: Uvicorn 워커가 여러 개이거나 Docker 스케일아웃 시 각 프로세스가 별도의 OTP 저장소를 가져 인증이 실패함. 프로세스 재시작 시 모든 OTP 유실
- **해결**: Redis TTL 기반 저장소로 전환 필요 (세션 관리는 이미 Redis 사용 중)

#### 2. 외부 API 호출과 DB 커밋 간 트랜잭션 미보장
- **위치**: `src/api/v1/exercise/services/exercise_services.py:101-108`
- **문제**: `save_basic_information()`에서 DB에 데이터 기록 후 외부 API(`user_client.create_user_client()`) 호출, 이후 추가 DB 작업 수행. 외부 API 실패 시 이미 커밋된 DB 데이터와의 불일치 발생
- **해결**: savepoint/rollback 패턴 적용, 외부 API 호출을 트랜잭션 외부로 분리

#### 3. 회원탈퇴 처리 불완전 (GDPR 위반 가능)
- **위치**: `src/api/v1/exercise/services/exercise_services.py:510-551`
- **문제**: OTP 일치만으로 즉시 계정 삭제, 확인 단계/대기 기간/감사 로그 없음. 탈퇴 후에도 `AccessLogModel`, `HealthHistoryModel` 등에 전화번호 잔존
- **영향**: 개인정보 삭제 불완전, 관련 규정 위반 가능

#### 4. 문의번호 생성 시 Race Condition
- **위치**: `src/api/v1/more/services/inquiry_service.py:71-96`
- **문제**: 최신 문의번호 조회 → 파이썬에서 +1 → 저장하는 비원자적 패턴. 동시 요청 시 중복 번호 생성 가능
- **해결**: DB 시퀀스 사용 또는 유니크 제약조건 + 재시도 패턴

#### 5. OTP 딕셔너리 메모리 누수
- **위치**: `src/api/auth/auth.py:70-72`
- **문제**: OTP 요청 후 인증하지 않으면 `otp_store` 항목이 영구 잔류. 클린업 메커니즘 없음
- **영향**: 장기 운영 시 메모리 사용량 무한 증가

### HIGH — 조기 수정 권장

#### 6. 회원 목록 조회 N+1 쿼리 + 메모리 기반 페이지네이션
- **위치**: `src/api/v1/cms/service/member/services/member_setting_service.py:77-211`
- **문제**: 전체 회원을 메모리로 로드(110행) → 루프 내에서 회원별로 `AccessLogModel`, `UserTreatmentModel` 개별 쿼리(119-145행) → 파이썬에서 필터링/페이지네이션(200-203행)
- **영향**: 회원 1,000명 기준 약 2,001회 DB 쿼리 발생. 데이터 증가 시 OOM 위험
- **해결**: `joinedload()` 또는 서브쿼리로 통합, DB 레벨 `OFFSET`/`LIMIT` 적용

#### 7. LIKE 연산자 SQL Injection
- **위치**: `src/api/v1/cms/service/faq_management/services/faq_management_service.py:114-115`
- **문제**: `FaqManagementModel.question.like(f"%{request.search_value}%")` — 사용자 입력의 `%`, `_` 와일드카드 미이스케이프
- **해결**: `search_value`의 특수문자 이스케이프 처리

#### 8. Pydantic 스키마 입력값 검증 부재
- **위치**: 전반적인 스키마 파일들
- **문제**: `height: float`, `weight: float` 범위 미제한, 문자열 필드 최대 길이 미지정, 생년월일 미래 날짜 허용
- **영향**: 비정상 데이터 저장, BMI 등 계산 결과 무의미

#### 9. 스케줄러 DB 세션 미반환
- **위치**: `src/scheduler/tasks.py`
- **문제**: `get_db_session()`으로 생성한 세션이 예외 발생 시 `close()` 호출 없이 누수. `daily_job_loader()`는 아예 `close()` 없음
- **해결**: `try/finally` 또는 컨텍스트 매니저로 세션 관리

#### 10. 외부 API 호출 타임아웃/재시도 없음
- **위치**: `src/wrs/api/` 전반, `exercise_services.py:101,267`
- **문제**: WRS API, Firebase 등 외부 서비스 호출 시 타임아웃 미설정. 외부 서비스 장애 시 요청이 무한 대기
- **해결**: `requests` 호출에 `timeout` 파라미터 추가, 재시도 로직(tenacity 등) 적용

### MEDIUM — 리팩토링 시 개선

#### 11. ORM 쿼리 스타일 혼용
- **위치**: 코드베이스 전반
- **문제**: 레거시 `db.query(Model).filter()` 방식과 SQLAlchemy 2.0 `db.execute(select())` 방식이 파일 내에서도 혼재
- **예시**: `exercise_services.py`에서 63행(구식)과 116행(신식) 공존

#### 12. `configs.py`에서 `os.getenv()`와 Pydantic Settings 이중 사용
- **위치**: `src/core/configs.py:9-31`
- **문제**: Pydantic `BaseSettings`가 `.env` 파일을 자동 로드하는데, 각 필드에 `os.getenv()`로 기본값을 또 설정. Pydantic의 환경변수 우선순위 체계를 우회하여 `.env` 파일 값이 무시될 수 있음
- **해결**: `os.getenv()` 제거, Pydantic의 기본값 메커니즘 사용

#### 13. 미들웨어 테넌트 검증 부재
- **위치**: `src/core/middleware.py:13-22`
- **문제**: `UserValidationMiddleware`가 `x-api-key` 헤더값을 DB 검증 없이 그대로 `request.state.api_key`에 저장. 존재하지 않는 테넌트 ID도 통과
- **영향**: 인증 단계에서 잘못된 테넌트로 요청 처리 시도

#### 14. 에러 처리 일관성 부족
- **문제**: 일부 서비스는 예외를 발생시키고, 일부는 `None`을 묵시적으로 반환. `ApplicationException` 핸들러와 하위 예외 핸들러의 응답 포맷도 불일치 (`handle_application_exception`은 `{"error": msg}`, 나머지는 `CommonResponse`)

#### 15. 스케줄러에서 `pytz` 대신 표준 라이브러리 사용 권장
- **위치**: `src/scheduler/config_scheduler.py`
- **문제**: Python 3.9+에서 `zoneinfo`가 표준 라이브러리에 포함됨. `pytz`의 `localize()` 패턴은 deprecated 방향
- **해결**: `from zoneinfo import ZoneInfo` 사용

### LOW — 코드 품질

#### 16. 매직 넘버 다수 사용
- **위치**: `summary_service.py`(180일), `exercise_services.py`(365일) 등
- **해결**: 상수로 추출하여 `data_constants.py`에 정의

#### 17. S3 삭제 메서드 API 오사용
- **위치**: `src/core/configuration/s3_configuration.py:76`
- **문제**: `delete_object()`에 `Delete` 파라미터 전달 — 이는 `delete_objects()`의 파라미터. 실제로 삭제가 동작하지 않을 수 있음

#### 18. `FaqManagementModel`이 `AuditTable`을 상속하지 않음
- **위치**: `src/core/models/models.py:342`
- **문제**: 다른 모든 모델은 `AuditTable(Base)`를 상속하는데, `FaqManagementModel`만 `Base`를 직접 상속하고 `created_at`/`updated_at`을 수동 정의. `onupdate=utcnow` 누락으로 수정 시각 자동 갱신 안 됨
