# NFC Module Analysis Report

> **Analysis Type**: Gap Analysis / Code Quality / Performance Analysis
>
> **Project**: meli_exercise_be (FastAPI Multi-tenant Fitness/Health Platform)
> **Analyst**: Claude Code (bkit-gap-detector)
> **Date**: 2026-02-16
> **Design Doc**: [pure-cuddling-hennessy.md](Plan file: ~/.claude/plans/pure-cuddling-hennessy.md)

### Pipeline References

| Phase | Document | Verification Target |
|-------|----------|---------------------|
| Plan | `~/.claude/plans/pure-cuddling-hennessy.md` | NFC room data API design |
| Convention | `CLAUDE.md` | Project coding conventions |

---

## 1. Analysis Overview

### 1.1 Analysis Purpose

NFC demo module design document 대비 실제 구현의 일치율을 측정하고, 설계 이후 추가된 기능 4개 엔드포인트와 4개 데이터 섹션의 품질을 검증한다.

### 1.2 Analysis Scope

- **Design Document**: `~/.claude/plans/pure-cuddling-hennessy.md`
- **Implementation Path**: `src/api/v1/nfc/`, `src/core/models/models.py`, `src/core/configs.py`, `src/main.py`
- **Analysis Date**: 2026-02-16

---

## 2. Gap Analysis (Design vs Implementation)

### 2.1 API Endpoints

| Design | Implementation | Status | Notes |
|--------|---------------|--------|-------|
| `GET /api/nfc/{room_id}` | `GET /api/nfc/session/{session_id}` | Changed | session_id 기반으로 변경, 만료 검증 + last_read_at 기록 추가 |
| - | `POST /api/nfc/{room_id}/{user_id}` | Added | NFC 세션 생성 엔드포인트 추가 (설계에 없음) |
| - | `GET /api/nfc/{room_id}/session` | Added | 활성 세션 조회 엔드포인트 추가 (설계에 없음) |
| - | `GET /api/nfc/patient/{user_id}` | Added | user_id 직접 조회 엔드포인트 추가 (설계에 없음) |
| - | `GET /api/nfc/{room_id}/history` | Added | 방별 NFC 태그 이력 조회 (cursor pagination) 추가 (설계에 없음) |

**Endpoint Summary**: 설계 1개 -> 구현 5개 (원래 엔드포인트는 변형 구현, 4개 신규 추가)

### 2.2 Data Model: NfcRoomInfoModel

| Field | Design | Implementation | Status | Notes |
|-------|--------|---------------|--------|-------|
| id | `String(36)`, PK | `String(36)`, PK | Match | |
| user_id | `String(36)`, NOT NULL | `String(36)`, NOT NULL | Match | |
| room_id | `String(36)`, NOT NULL | `String(36)`, NOT NULL | Match | |
| is_active | `Boolean`, nullable | Not present | Removed | 만료시간 기반 판단으로 대체됨 |
| created_at | `DateTime`, default=utcnow | `DateTime`, default=utcnow | Match | |
| expires_at | `DateTime`, nullable | `DateTime`, nullable | Match | |
| last_read_at | Not in design | `DateTime`, nullable | Added | 조회 시각 기록용 필드 추가 |
| UniqueConstraint | `(user_id, room_id, created_at)` | `(user_id, room_id, created_at)` | Match | |
| Base class | `Base` (not AuditTable) | `Base` (not AuditTable) | Match | 설계 의도 준수 |

### 2.3 Response Schema: NfcRoomResponse

| Field | Design | Implementation | Status | Notes |
|-------|--------|---------------|--------|-------|
| basic_info | `UserInfo` | `UserInfo` | Match | |
| bmi | `BMIChartData` | `BMIChartData` | Match | |
| blood_sugar | `BloodSugarChartData` | `BloodSugarChartData` | Match | |
| blood_pressure | `BloodPressureChartData` | `BloodPressureChartData` | Match | |
| radar_chart | `List[RadarData]` | `List[RadarData]` | Match | |
| body_score | `BodyScoreData` | `BodyScoreData` | Match | |
| expires_at | Not in design | `Optional[datetime]` | Added | 세션 만료 시간 노출 |
| step_count_info | Not in design | `StepCountInfo` | Added | 오늘/7일 평균 걸음수 |
| top5_workouts | Not in design | `List[Top5Workout]` | Added | 상위 5개 운동 부위 |
| workout_summary | Not in design | `WorkoutSummary` | Added | 수술 후 누적, 주/일 평균 |
| hourly_step_data | Not in design | `List[HourlyStepData]` | Added | 시간대별 걸음수/거리/속도 |

### 2.4 Service Logic Comparison

| Design Step | Implementation | Status | Notes |
|-------------|---------------|--------|-------|
| nfc_room_info 조회 (room_id, is_active=True, 미만료, 최신) | session_id로 직접 조회 + expires_at 만료 검증 | Changed | is_active 제거, session_id 기반으로 변경 |
| user_tenants 조회 -> tenant_id, role_id | user_tenants 조회 + TenantModel 조회 (tenant_name) | Extended | tenant_name도 추가 조회 |
| MemberInfoHistory 생성 | MemberInfoHistory(id=user_id, belong_id=tenant_id) | Match | |
| CurrentUser fake 객체 생성 | CurrentUser(user_id, phone="", role, tenant) | Match | |
| 6개 서비스 순차 호출 | 6개 서비스 순차 호출 + 4개 추가 데이터 조회 | Extended | 10개 데이터 섹션으로 확장 |
| radar_chart 날짜 범위: 최근 7일 | `end_date - timedelta(days=6)` (7일간) | Match | |
| NotFoundException (room not found) | NotFoundException("NFC session not found") | Match | |
| NotFoundException (user_tenant not found) | NotFoundException("User tenant not found") | Match | |

### 2.5 Route Registration (main.py)

| Design | Implementation | Status |
|--------|---------------|--------|
| `from src.api.v1.nfc.routes import nfc_route` | `from src.api.v1.nfc.routes import nfc_route` | Match |
| `mobile_app.include_router(nfc_route.router, prefix=API)` | `mobile_app.include_router(nfc_route.router, prefix=API)` | Match |
| MOBILE_ROUTES 루프 밖에 별도 등록 | line 110: 루프 아래 별도 등록 | Match |

### 2.6 Environment Configuration

| Design | Implementation | Status |
|--------|---------------|--------|
| Not explicitly in design | `NFC_ROOM_EXPIRE_MINUTES: int = os.getenv("NFC_ROOM_EXPIRE_MINUTES", 1)` in configs.py | Added | 만료 시간을 환경변수로 관리 |
| NFC path constant | `NFC = "/nfc"` in path_constants.py:64 | Match |

### 2.7 Match Rate Summary

```
+---------------------------------------------+
|  Overall Design Match Rate: 82%              |
+---------------------------------------------+
|  Match:          14 items (56%)              |
|  Extended/Added:  9 items (36%)              |
|  Changed:         1 item  (4%)               |
|  Removed:         1 item  (4%)               |
|  Not Implemented: 0 items (0%)               |
+---------------------------------------------+
```

**Note**: 설계에 정의된 모든 핵심 기능이 구현되었고, 미구현 항목은 없다. Match Rate 82%는 설계 이후 기능 확장(4개 엔드포인트, 4개 데이터 섹션)으로 인한 것이며, 의도적 변경이다.

---

## 3. Code Quality Analysis

### 3.1 Complexity Analysis

| File | Function | Lines | Complexity | Status | Note |
|------|----------|-------|------------|--------|------|
| nfc_service.py | `_build_patient_response` | 53 | Medium | OK | 10개 데이터 조회 오케스트레이션으로 적절 |
| nfc_service.py | `get_nfc_room_data` | 24 | Low | OK | 세션 검증 + 위임 |
| nfc_service.py | `get_workout_summary` | 87 | High | Warning | 통계 쿼리 3개 + 조건 분기가 한 함수에 집중 |
| nfc_service.py | `get_hourly_step_data` | 48 | Medium | OK | KST 변환 로직 포함 |
| nfc_service.py | `get_top5_workouts` | 22 | Low | OK | Raw SQL 단일 쿼리 |
| nfc_service.py | `get_nfc_room_history` | 38 | Medium | OK | Cursor pagination |

### 3.2 Code Smells

| Type | File | Location | Description | Severity |
|------|------|----------|-------------|----------|
| datetime serializer 중복 | nfc_schema.py | L17-22, L46-48, L59-61, L98-100 | `_serialize_utc_datetime` 유틸 함수로 추출 완료, 3개 클래스에서 `@field_serializer` 반복 선언 | Info |
| Magic number | nfc_service.py | L114 | `timedelta(days=6)` -- 상수 미정의 | Low |
| Magic number | nfc_service.py | L172 | `timedelta(hours=9)` KST offset 반복 (L172, L234, L235, L239) | Low |
| Magic string | nfc_service.py | L317 | `"%인공관절%치환술%"` 하드코딩 | Low |
| Raw SQL | nfc_service.py | L199-216 | `get_top5_workouts`에서 raw SQL text() 사용 | Medium |

### 3.3 Security Issues

| Severity | File | Location | Issue | Recommendation |
|----------|------|----------|-------|----------------|
| Warning | nfc_route.py | 전체 | 모든 엔드포인트가 비인증 (Depends(require_permission) 없음) | 설계 의도이나, rate limiting 또는 IP 기반 접근 제어 고려 필요 |
| Warning | nfc_service.py | L199-216 | `get_top5_workouts`에서 raw SQL 사용 -- user_id는 바인드 파라미터로 전달되어 SQL injection 방지됨 | 안전하나 ORM 쿼리로 전환 권장 |
| Info | nfc_route.py | L15 | `POST /{room_id}/{user_id}` 비인증으로 누구나 세션 생성 가능 | 악의적 세션 생성 방지 필요 (API key, rate limit 등) |
| Info | nfc_route.py | L45 | `GET /patient/{user_id}` 비인증으로 user_id만 알면 환자 데이터 접근 가능 | UUID 기반이라 추측 어려우나 민감 데이터 노출 위험 |

### 3.4 Timezone Handling

| Location | Method | Status | Note |
|----------|--------|--------|------|
| nfc_service.py:36 | `datetime.now(timezone.utc)` | OK | UTC 사용 |
| nfc_service.py:152-153 | naive datetime을 UTC로 보정 | OK | DB에서 naive로 반환될 경우 대비 |
| nfc_service.py:172 | `timedelta(hours=9)` KST 변환 | Warning | `zoneinfo.ZoneInfo("Asia/Seoul")` 사용 권장 (DST 미적용이므로 한국은 무방하나 표준 방식 아님) |
| nfc_service.py:234-239 | KST 기준 오늘 시작/끝 UTC 계산 | OK | 정확한 변환이나 매직넘버 사용 |
| nfc_schema.py:20-22 | naive -> UTC 보정 + ISO 8601 직렬화 | OK | `.%f` 밀리초 3자리 + "Z" 접미사 |

### 3.5 Error Handling

| Location | Error | Handler | Status | Note |
|----------|-------|---------|--------|------|
| nfc_service.py:73 | NFC session not found | `NotFoundException` (404) | OK | |
| nfc_service.py:91 | User tenant not found | `NotFoundException` (404) | OK | |
| nfc_service.py:145-155 | NFC session not found / expired | `NotFoundException` (404) | OK | 만료된 세션도 404 처리 |
| nfc_service.py:108-117 | 기존 서비스 호출 실패 | 기존 예외 핸들러 위임 | OK | 설계 의도 준수 |
| nfc_route.py:15-22 | create_nfc_room 실패 | 글로벌 핸들러 | Warning | DB unique constraint 위반 시 500 에러 -- 명시적 처리 없음 |

---

## 4. Performance Analysis

### 4.1 Query Count per Request

| Endpoint | DB Queries | External Calls | Estimated Time | Note |
|----------|-----------|----------------|----------------|------|
| `GET /session/{session_id}` | 13+ (1 NFC + 1 user_tenant + 1 tenant + 6 기존 서비스 + 3 추가 + 1 last_read_at update) | 0 | 200-500ms | 순차 처리 |
| `GET /patient/{user_id}` | 12+ (1 user_tenant + 1 tenant + 6 기존 서비스 + 3 추가) | 0 | 200-500ms | 순차 처리 |
| `POST /{room_id}/{user_id}` | 2 (INSERT + refresh) | 0 | 20-50ms | |
| `GET /{room_id}/session` | 1 | 0 | 10-30ms | |
| `GET /{room_id}/history` | 1-2 (cursor 조회 포함) | 0 | 20-50ms | JOIN 3 tables |

### 4.2 Bottlenecks

| Location | Problem | Impact | Recommendation |
|----------|---------|--------|----------------|
| `_build_patient_response` | 10개 데이터 조회 순차 실행 | 총 응답시간 = sum(각 쿼리시간) | 독립 쿼리는 `asyncio.gather()` 병렬화 가능 (FastAPI async endpoint 전환 필요) |
| `get_top5_workouts` | jsonb_array_elements 연산 | body_parts 데이터 증가 시 성능 저하 | workouts_activity 테이블 인덱스 확인 필요 |
| `get_hourly_step_data` | KST 변환 연산이 WHERE 절이 아닌 GROUP BY에만 사용 | OK | start_at 인덱스 활용 가능 |
| `get_workout_summary` | 3개 별도 쿼리 (전체 통계, 수술 후 통계, 일 평균 걸음수) | 쿼리 수 증가 | CTE 또는 단일 쿼리로 통합 가능 |

---

## 5. Response Format Compliance

### 5.1 CommonResponse Wrapping

| Endpoint | CommonResponse | Status |
|----------|---------------|--------|
| `POST /{room_id}/{user_id}` | `CommonResponse(message=Message(code=201), data=..., success=True)` | OK |
| `GET /{room_id}/session` | `CommonResponse(message=Message(code=200), data=..., success=True)` | OK |
| `GET /session/{session_id}` | `CommonResponse(message=Message(code=200), data=..., success=True)` | OK |
| `GET /patient/{user_id}` | `CommonResponse(message=Message(code=200), data=..., success=True)` | OK |
| `GET /{room_id}/history` | `CommonResponse(message=Message(code=200), data=..., success=True)` | OK |

### 5.2 CamelCaseModel Inheritance

| Schema | Inherits CamelCaseModel | Status |
|--------|------------------------|--------|
| `StepCountInfo` | Yes | OK |
| `Top5Workout` | Yes | OK |
| `NfcRoomHistory` | Yes | OK |
| `NfcSessionResponse` | Yes | OK |
| `WorkoutSummary` | Yes | OK |
| `HourlyStepData` | Yes | OK |
| `NfcRoomResponse` | Yes | OK |

### 5.3 datetime Serialization (ISO 8601 + Z)

| Schema | Fields | Serializer | Format | Status |
|--------|--------|------------|--------|--------|
| `NfcRoomHistory` | created_at, expires_at, last_read_at | `_serialize_utc_datetime` | `YYYY-MM-DDTHH:MM:SS.sssZ` | OK |
| `NfcSessionResponse` | created_at, expires_at, last_read_at | `_serialize_utc_datetime` | `YYYY-MM-DDTHH:MM:SS.sssZ` | OK |
| `NfcRoomResponse` | expires_at | `_serialize_utc_datetime` | `YYYY-MM-DDTHH:MM:SS.sssZ` | OK |

**Note**: `_serialize_utc_datetime` 유틸 함수가 모듈 레벨에서 정의되어 3개 클래스에서 재사용됨. 중복 제거 완료 상태.

---

## 6. Architecture Compliance

### 6.1 Feature Module Pattern

| Expected | Actual | Status |
|----------|--------|--------|
| `src/api/v1/nfc/routes/` | `src/api/v1/nfc/routes/nfc_route.py` | OK |
| `src/api/v1/nfc/schemas/` | `src/api/v1/nfc/schemas/nfc_schema.py` | OK |
| `src/api/v1/nfc/services/` | `src/api/v1/nfc/services/nfc_service.py` | OK |
| `src/api/v1/nfc/repository/` (optional) | Not present | OK (직접 쿼리 -- 기존 패턴 준수) |

### 6.2 Layer Dependency

| From | To | Import | Status |
|------|----|--------|--------|
| routes | services | `from src.api.v1.nfc.services import nfc_service` | OK |
| routes | schemas | Implicit (via service return types) | OK |
| routes | core.commons | `CommonResponse, Message` | OK |
| routes | core.constants | `NFC` | OK |
| routes | core.database | `get_db` | OK |
| services | schemas | `NfcRoomResponse, NfcSessionResponse, ...` | OK |
| services | models | `NfcRoomInfoModel, UserModel, ...` | OK |
| services | existing services | `exercise_services, summary_service` | OK |
| services | core.configs | `settings` | OK |
| services | core.exception | `NotFoundException` | OK |

### 6.3 Architecture Score

```
+---------------------------------------------+
|  Architecture Compliance: 100%               |
+---------------------------------------------+
|  Feature module pattern:   OK                |
|  Layer dependency:         OK (no violations)|
|  File placement:           OK                |
|  Naming convention:        OK                |
+---------------------------------------------+
```

---

## 7. Convention Compliance

### 7.1 Naming Convention

| Category | Convention | Actual | Status | Notes |
|----------|-----------|--------|--------|-------|
| Module folder | kebab-case or lowercase | `nfc` | OK | |
| Route file | snake_case.py | `nfc_route.py` | OK | |
| Service file | snake_case.py | `nfc_service.py` | OK | |
| Schema file | snake_case.py | `nfc_schema.py` | OK | |
| Functions | snake_case | `get_nfc_room_data`, `create_nfc_room`, etc. | OK | |
| Classes | PascalCase | `NfcRoomResponse`, `StepCountInfo`, etc. | OK | |
| Constants | UPPER_SNAKE_CASE | `NFC_ROOM_EXPIRE_MINUTES`, `NFC` | OK | |
| Path constant | UPPER_SNAKE_CASE | `NFC = "/nfc"` | OK | |

### 7.2 Import Order

File: `nfc_service.py`

| Order | Category | Actual | Status |
|-------|----------|--------|--------|
| 1 | Standard library | `uuid, datetime, timedelta, timezone` | OK |
| 2 | Third-party | `sqlalchemy` | OK |
| 3 | Internal (src.api) | `auth_schemas, member_history_schema, exercise_services, nfc_schema, summary_service` | OK |
| 4 | Internal (src.core) | `configs, application_exceptions, models` | OK |

File: `nfc_route.py`

| Order | Category | Actual | Status |
|-------|----------|--------|--------|
| 1 | Standard library | `typing` | OK |
| 2 | Third-party | `fastapi, sqlalchemy, starlette` | OK |
| 3 | Internal (src.api) | `nfc_service` | OK |
| 4 | Internal (src.core) | `response_commons, path_constants, database` | OK |

### 7.3 Code Style

| Rule | Compliance | Notes |
|------|-----------|-------|
| Black (line-length=130) | OK | 모든 라인 130자 이내 |
| SQLAlchemy 2.0 스타일 (select()) | OK | 모든 ORM 쿼리가 `db.execute(select(...))` 사용 |
| CamelCaseModel 상속 | OK | 모든 스키마 클래스 |
| 에러 메시지 하드코딩 | Warning | `"NFC session not found"`, `"User tenant not found"` 등이 서비스에 직접 작성됨. `error_message_commons.py` 사용 권장 |

### 7.4 Convention Score

```
+---------------------------------------------+
|  Convention Compliance: 95%                  |
+---------------------------------------------+
|  Naming:              100%                   |
|  Import Order:         100%                  |
|  Code Style:           95%                   |
|  Error Messages:       80% (-5%)             |
+---------------------------------------------+
```

---

## 8. Overall Score

```
+---------------------------------------------+
|  Overall Score: 88/100                       |
+---------------------------------------------+
|  Design Match:             82 points         |
|  Code Quality:             85 points         |
|  Security:                 78 points         |
|  Performance:              80 points         |
|  Response Format:         100 points         |
|  Architecture Compliance: 100 points         |
|  Convention Compliance:    95 points         |
+---------------------------------------------+
```

| Category | Score | Status |
|----------|:-----:|:------:|
| Design Match | 82% | Warning |
| Code Quality | 85% | Warning |
| Security | 78% | Warning |
| Performance | 80% | Warning |
| Response Format | 100% | OK |
| Architecture Compliance | 100% | OK |
| Convention Compliance | 95% | OK |
| **Overall** | **88%** | **Warning** |

---

## 9. Differences Summary

### 9.1 Missing Features (Design O, Implementation X)

| Item | Design Location | Description |
|------|-----------------|-------------|
| is_active 필드 | Plan:19 | `NfcRoomInfoModel.is_active` 필드가 모델에서 제거됨. expires_at 기반 만료 판단으로 대체 |

### 9.2 Added Features (Design X, Implementation O)

| Item | Implementation Location | Description |
|------|------------------------|-------------|
| POST /{room_id}/{user_id} | nfc_route.py:15 | NFC 세션 생성 엔드포인트 |
| GET /{room_id}/session | nfc_route.py:25 | 활성 세션 조회 엔드포인트 |
| GET /patient/{user_id} | nfc_route.py:45 | user_id 직접 조회 엔드포인트 |
| GET /{room_id}/history | nfc_route.py:55 | 방별 NFC 태그 이력 (cursor pagination) |
| last_read_at 필드 | models.py:377 | 마지막 조회 시각 기록용 필드 |
| NFC_ROOM_EXPIRE_MINUTES | configs.py:30 | 환경변수 기반 만료 시간 설정 |
| WorkoutSummary | nfc_schema.py:64 | 수술 후 누적, 주/일 평균 운동 통계 |
| HourlyStepData | nfc_schema.py:78 | 시간대별 걸음수, 거리, 속도 |
| StepCountInfo | nfc_schema.py:25 | 오늘/7일 평균 걸음수 |
| Top5Workout | nfc_schema.py:30 | 상위 5개 운동 부위 |
| NfcSessionResponse | nfc_schema.py:51 | 세션 정보 응답 스키마 |
| NfcRoomHistory | nfc_schema.py:35 | 이력 조회 응답 스키마 |
| expires_at in response | nfc_schema.py:86 | 응답에 세션 만료 시간 포함 |

### 9.3 Changed Features (Design != Implementation)

| Item | Design | Implementation | Impact |
|------|--------|----------------|--------|
| 메인 조회 엔드포인트 | `GET /{room_id}` (room_id 기반) | `GET /session/{session_id}` (session_id 기반) | Medium -- 클라이언트 연동 시 경로 변경 필요 |
| 세션 식별 방식 | is_active + room_id + 최신 created_at | session_id 직접 조회 + expires_at 검증 | Low -- 더 명확한 식별 |
| 응답 데이터 | 6개 섹션 | 10개 섹션 (6개 기존 + 4개 추가) | Medium -- 응답 크기 증가 |

---

## 10. Recommended Actions

### 10.1 Immediate (HIGH priority)

| Priority | Item | File | Description |
|----------|------|------|-------------|
| 1 | 에러 메시지 상수화 | nfc_service.py:73,91,146,149,155 | `"NFC session not found"` 등을 `error_message_commons.py`로 이동 |
| 2 | 비인증 API Rate Limiting | nfc_route.py 전체 | 5개 엔드포인트 모두 비인증 -- slowapi 등으로 요청 제한 추가 권장 |

### 10.2 Short-term (MEDIUM priority)

| Priority | Item | File | Expected Impact |
|----------|------|------|-----------------|
| 1 | KST 매직넘버 상수화 | nfc_service.py:172,234,235,239 | `timedelta(hours=9)` -> `KST_OFFSET = timedelta(hours=9)` 또는 `ZoneInfo("Asia/Seoul")` |
| 2 | `get_workout_summary` 함수 분할 | nfc_service.py:273-358 | 87줄, 3개 독립 쿼리 -> 각각 헬퍼 함수로 분리 |
| 3 | Raw SQL ORM 전환 | nfc_service.py:199-216 | `get_top5_workouts`의 raw SQL을 SQLAlchemy ORM으로 전환 (jsonb 연산은 `func.jsonb_array_elements` 사용) |
| 4 | `_serialize_utc_datetime` 공용 모듈화 | nfc_schema.py:17-22 | `src/core/commons/`로 이동하여 다른 모듈에서도 재사용 가능하게 |

### 10.3 Long-term (LOW priority)

| Item | File | Notes |
|------|------|-------|
| 수술명 하드코딩 제거 | nfc_service.py:317 | `"%인공관절%치환술%"` -> 상수 또는 설정값으로 |
| radar_chart 날짜 범위 상수화 | nfc_service.py:114 | `timedelta(days=6)` -> `RADAR_CHART_DAYS = 7` |
| async 엔드포인트 전환 | nfc_route.py, nfc_service.py | `_build_patient_response`의 10개 순차 쿼리를 병렬화 |

---

## 11. Design Document Updates Needed

설계 이후 구현에서 추가/변경된 항목을 설계 문서에 반영해야 한다.

- [ ] `is_active` 필드 제거 반영 (expires_at 기반 만료 판단으로 설계 변경)
- [ ] `last_read_at` 필드 추가 반영
- [ ] 5개 엔드포인트 전체 스펙 문서화 (POST create, GET session, GET patient by session, GET patient by user, GET history)
- [ ] `NFC_ROOM_EXPIRE_MINUTES` 환경변수 추가 반영
- [ ] 4개 추가 데이터 섹션 스키마 문서화 (WorkoutSummary, HourlyStepData, StepCountInfo, Top5Workout)
- [ ] cursor pagination 스펙 문서화

---

## 12. Next Steps

- [ ] 에러 메시지 상수를 `error_message_commons.py`에 추가
- [ ] 비인증 API에 대한 보안 정책 수립 (rate limiting, IP whitelist 등)
- [ ] 설계 문서를 현재 구현에 맞게 업데이트 (Option 2: 설계를 구현에 맞춤)
- [ ] 성능 테스트 수행 (특히 `GET /session/{session_id}`, `GET /patient/{user_id}` 응답 시간)

---

## Version History

| Version | Date | Changes | Author |
|---------|------|---------|--------|
| 1.0 | 2026-02-16 | Initial gap analysis | Claude Code (bkit-gap-detector) |
