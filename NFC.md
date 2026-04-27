# NFC 기능 분석 및 작업 기록

> **분석 범위**: 커밋 `306a2a5` (NFC demo 기능 최초 추가) → `HEAD` (`4e89c53` 시점)
> **작성일**: 2026-04-28
> **분석 대상**: `src/api/v1/nfc/` 모듈 전체 + 관련 통합 지점

---

## 1. 개요

### 1.1 기능 목적

NFC 디바이스(병원/기관 진료실 비치)에 환자가 카드/태그를 태깅하면, 진료실 디스플레이에서 해당 환자의 운동·건강 데이터를 즉시 확인할 수 있게 하는 기능입니다.

### 1.2 사용 시나리오

```
환자 (모바일 앱)              진료실 디스플레이
       │                            │
   NFC 태깅                          │
       │ POST /nfc/{room_id}/{user_id}
       ├───────────────────────────► │ 세션 생성
       │                            │
       │                       GET /nfc/{room_id}/session
       │                            │ ◄─── 폴링 (5초 간격)
       │                            │
       │                       GET /nfc/session/{id}
       │                            │ ◄─── 환자 데이터 조회
       │                            │
       │                       [환자 정보 표시]
```

---

## 2. 아키텍처

### 2.1 디렉토리 구조

```
src/api/v1/nfc/
├── __init__.py
├── routes/
│   ├── __init__.py
│   └── nfc_route.py          # 5개 엔드포인트
├── schemas/
│   ├── __init__.py
│   └── nfc_schema.py         # Pydantic 응답 모델
└── services/
    ├── __init__.py
    └── nfc_service.py        # 비즈니스 로직 (909줄, 단일 모듈)
```

### 2.2 통합 지점

| 위치 | 역할 |
|------|------|
| `src/main.py:30, 110` | `mobile_app`에 `nfc_route.router`를 prefix `/api/meli`로 마운트 |
| `src/core/models/models.py:369` | `NfcRoomInfoModel` 정의 (테이블: `nfc_room_info`) |
| `src/core/configs.py:30` | `NFC_ROOM_EXPIRE_MINUTES` 환경변수 (기본 1분) |
| `src/core/constants/path_constants.py:64` | 라우터 prefix 상수 `NFC = "/nfc"` |

### 2.3 외부 의존성 (재사용 패턴)

NFC 모듈은 기존 `summary_service`의 함수를 그대로 재사용합니다:
- `summary_service.get_workout_time_chart()` — 운동 시간 그룹 평균
- `summary_service.get_radar_data()` — 레이더 차트
- `summary_service.get_body_score()` — 종합 점수

이 함수들은 `CurrentUser` 의존성을 받기 때문에, NFC는 인증 없이 호출되지만 **fake `CurrentUser` 객체를 합성**하여 전달합니다 (`nfc_service.py:805-810`).

---

## 3. 데이터 모델

### `NfcRoomInfoModel` (`nfc_room_info` 테이블)

```python
class NfcRoomInfoModel(Base):
    id: str (PK, UUID)
    user_id: str (36)
    room_id: str (36)
    created_at: datetime (default: utcnow)
    expires_at: Optional[datetime]
    last_read_at: Optional[datetime]

    __table_args__ = (UniqueConstraint("user_id", "room_id", "created_at"),)
```

**필드 의미:**
- `room_id`: 진료실(디스플레이) 식별자
- `user_id`: 환자 사용자 ID
- `expires_at`: 세션 만료 시각 (생성 시 `created_at + NFC_ROOM_EXPIRE_MINUTES`)
- `last_read_at`: 디스플레이가 환자 데이터를 마지막으로 조회한 시각 (재조회 추적용)

> ⚠️ `AuditTable` 미상속. 다른 모델 대부분은 `AuditTable`을 상속하지만 이 모델은 `Base`를 직접 상속.

---

## 4. API 엔드포인트 명세

라우터 prefix: `/nfc` (mobile_app의 `/api/meli` 하위 → 최종 경로 `/api/meli/nfc/...`)
**모든 엔드포인트가 인증 미적용** (`require_permission` 의존성 없음).

**Swagger UI**: https://stage.meli-health.onemedics.net/api/docs

### 4.1 `POST /{room_id}/{user_id}` — NFC 세션 생성

| 항목 | 내용 |
|------|------|
| 호출자 | 모바일 앱 (환자가 NFC 태깅 시) |
| 동작 | 새 `NfcRoomInfoModel` 레코드 생성, `expires_at = now + NFC_ROOM_EXPIRE_MINUTES` |
| 응답 | `NfcSessionResponse` (id, user_id, room_id, created_at, expires_at, last_read_at) |
| 상태 | 201 Created |

### 4.2 `GET /{room_id}/session` — 활성 세션 조회 (폴링)

| 항목 | 내용 |
|------|------|
| 호출자 | 진료실 디스플레이 (5초 간격 폴링) |
| 동작 | `room_id`에 대해 `expires_at > now`인 가장 최근 세션 1건 반환 |
| 응답 | `NfcSessionResponse` |
| 에러 | 활성 세션 없으면 404 (`NotFoundException`) |

### 4.3 `GET /session/{session_id}` — 세션 ID로 환자 데이터 조회

| 항목 | 내용 |
|------|------|
| 호출자 | 진료실 디스플레이 (활성 세션 발견 후) |
| 동작 | 세션 유효성 검증 → 환자 데이터 빌드, 성공 시 `last_read_at` 업데이트 |
| 응답 | `NfcRoomResponse` (전체 환자 데이터) |
| 에러 | 세션 없거나 만료 시 404 |

### 4.4 `GET /patient/{user_id}` — 사용자 ID 직접 조회

| 항목 | 내용 |
|------|------|
| 호출자 | 일반 디버그/테스트 목적 |
| 동작 | 사용자의 가장 최근 NFC 세션의 `room_id`로 직전 방문 정보 추출 후 환자 데이터 빌드 |
| 응답 | `NfcRoomResponse` |
| 비고 | 세션 만료 검증 없음 |

### 4.5 `GET /{room_id}/history` — 진료실 방문 이력

| 항목 | 내용 |
|------|------|
| 호출자 | 진료실 관리자 화면 |
| 쿼리 파라미터 | `limit` (1-100, 기본 20), `cursor` (세션 ID, 옵션) |
| 동작 | `created_at` 내림차순으로 방문 이력 + 사용자 정보 join 페이지네이션 |
| 응답 | `List[NfcRoomHistory]` |

---

## 5. 응답 스키마: `NfcRoomResponse`

`GET /session/{id}` 및 `GET /patient/{user_id}`의 핵심 응답입니다. 9개 섹션으로 구성됩니다.

### 5.1 전체 구조

```python
NfcRoomResponse:
  basic_info: NfcBasicInfo              # 환자 기본 정보
  treatments: List[NfcTreatment]        # 진단/치료 이력
  bmi: NfcBMI                           # BMI 카드
  blood_pressure: NfcBloodPressure      # 혈압 카드
  blood_sugar: NfcBloodSugar            # 혈당 카드
  step_count: NfcStepCount              # 걸음수 카드
  radar_chart: List[RadarData]          # 레이더 차트 (summary_service 재사용)
  body_score: BodyScoreData             # 종합 점수 (summary_service 재사용)
  workout_summary: NfcWorkoutSummary    # 운동 요약 카드
```

### 5.2 카드 공통 패턴 (BMI / 혈압 / 혈당)

각 카드는 동일한 4개 필드를 가집니다:

```python
{
  current: { ...최신값... , status: "정상"/"고혈압"/... },
  previous: { ...직전 방문 값... },           # 비교 기준
  diff: { ...current - previous... },          # 증감
  chart_data: [ ...최근 12개월 월별 데이터... ]  # rolling 12-month window
}
```

**chart_data의 월별 구조:**
- `month`: `"2025-04"` 형식
- `input_count`: 해당 월 입력 횟수
- `latest`: 해당 월 최신 입력 최대 3건 (`entry_date`는 KST `YYYY-MM-DD HH:MM` 포맷)

### 5.3 걸음수 (`NfcStepCount`)

| 필드 | 설명 |
|------|------|
| `current.steps` | **최근 30일 일평균 걸음수** (걸음 있는 날만 카운트) |
| `current.status` | 라벨 분류 (10000+: 경보 수준의 빨리 걷기 / 7500+: 파워워킹 / 5000+: 건강증진 걷기 / 그외: 일상 걷기 / 0: 미입력) |
| `previous.steps` | 직전 방문 시점 기준 30일 평균 |
| `average_distance` | 30일 일평균 이동거리 (km, STRIDE_LENGTH=60cm 기준) |
| `average_velocity` | 30일 일평균 이동속도 (km/h) |
| `latest` | 최근 30일 일별 걸음수 (`day`, `step_count`) |

### 5.4 운동 요약 (`NfcWorkoutSummary`)

| 필드 | 설명 |
|------|------|
| `top5_workouts` | 사용자가 가장 많이 한 운동 부위 Top 5 (`body_part`, `count`, `diff`) — `workouts_activity.body_parts` JSONB 집계 |
| `average_workout_day_per_week` | 첫 운동일~현재 기준 주 평균 운동 일수 |
| `average_workout_duration_per_day` | 일평균 운동 시간 (분) |
| `average_workout_count_per_day` | 일평균 운동 횟수 |
| `my_average` | 본인의 운동 시간 평균 (summary_service 재사용) |
| `healthy_group_average` | 정상 그룹 평균 (BMI 정상 + 치료 없음) |
| `cohort_average` | 동일 치료군 평균 |

---

## 6. 핵심 서비스 함수

`nfc_service.py` 909줄 중 주요 함수입니다.

### 6.1 진입점 (라우트 핸들러)

| 함수 | 역할 |
|------|------|
| `create_nfc_room()` | 세션 레코드 생성 |
| `get_nfc_session()` | room_id로 활성 세션 조회 |
| `get_nfc_room_data()` | session_id로 환자 데이터 빌드 + `last_read_at` 갱신 |
| `get_patient_data()` | user_id 직접 조회 |
| `get_nfc_room_history()` | 진료실 방문 이력 |

### 6.2 응답 빌더

| 함수 | 역할 |
|------|------|
| `_build_patient_response()` | 메인 빌더, 9개 섹션 조립 |
| `_build_bmi_data()` | BMI 카드 (current/previous/diff/chart) |
| `_build_blood_pressure_data()` | 혈압 카드 |
| `_build_blood_sugar_data()` | 혈당 카드 (after_meal/fasting 대표값 결정 로직 포함) |
| `_build_step_count_data()` | 걸음수 카드 (30일 평균, 이동거리/속도) |
| `_build_workout_summary_data()` | 운동 요약 (Top5, 통계, 그룹 평균) |

### 6.3 헬퍼

| 함수 | 역할 |
|------|------|
| `_generate_rolling_12_months()` | 현재 월 기준 과거 12개월 키 생성 |
| `_to_kst_date_str()`, `_to_kst_datetime_str()` | UTC → KST 포맷 변환 |
| `_get_previous_visit_info()` | 직전 방문 datetime + 총 방문 수 |
| `_get_latest_health_record()` | 가장 최신 건강 이력 1건 |
| `_get_health_record_at_date()` | 특정 시점 이전 가장 최근 1건 |
| `_get_all_health_records_for_months()` | 12개월 전체 건강 이력 |
| `_determine_blood_sugar_representative()` | after_meal/fasting 중 우선순위로 대표값 결정 |
| `_get_step_count_status()` | 걸음수 → 라벨 (4단계) |

---

## 7. 데이터 흐름 요약

### 7.1 세션 생성 → 디스플레이 표시까지

```
[1] 환자 NFC 태깅
    POST /nfc/{room_id}/{user_id}
    → NfcRoomInfoModel INSERT
    → 응답: 세션 ID

[2] 디스플레이 폴링 (5초 간격)
    GET /nfc/{room_id}/session
    → 활성 세션 1건 조회
    → 404 또는 세션 정보 반환

[3] 세션 발견 시 환자 데이터 요청
    GET /nfc/session/{session_id}
    → _build_patient_response() 실행:
      ├─ User / UserTenant / Tenant 조회
      ├─ 직전 방문 정보 (현재는 임시 로직 — 9.1 참조)
      ├─ basic_info 조립
      ├─ treatments 조회 (UserTreatment + protocol_status 계산)
      ├─ BMI / 혈압 / 혈당 카드 빌드 (HealthHistoryModel)
      ├─ 걸음수 카드 (UserStepDailyModel)
      ├─ radar_chart / body_score (summary_service 재사용)
      └─ workout_summary (workouts_activity 집계 + summary_service)
    → last_read_at 업데이트
    → NfcRoomResponse 반환

[4] 디스플레이가 환자 데이터를 화면에 렌더링
```

### 7.2 fake CurrentUser 합성 (`nfc_service.py:805-810`)

```python
fake_current_user = CurrentUser(
    user_id=user_id,
    phone="",
    role=CurrentRole(id=role_id, name=""),
    tenant=CurrentTenant(id=tenant_id, name=tenant_name),
)
member = MemberInfoHistory(id=user_id, belong_id=tenant_id, role=role_id)
```

이 객체를 `summary_service.get_radar_data()`, `get_body_score()`, `get_workout_time_chart()`에 주입하여 기존 함수를 그대로 재사용합니다.
