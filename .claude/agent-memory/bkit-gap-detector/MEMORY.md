# Gap Detector Memory

## Project: meli_exercise_be
- FastAPI multi-tenant fitness/health platform (Python 3.12+)
- SQLAlchemy 2.0+ / PostgreSQL
- Feature module pattern: `src/api/v1/<feature>/routes/`, `schemas/`, `services/`
- Response: CommonResponse wrapper, CamelCaseModel for camelCase serialization
- Exceptions: ApplicationException hierarchy in `src/core/exception/`

## Analysis History

### NFC Module (2026-02-16)
- Overall Score: 88/100
- Design Match: 82% (1 endpoint designed, 5 implemented)
- All designed features implemented; 4 endpoints + 4 data sections added post-design
- Key changes: is_active removed, session_id based lookup, last_read_at added
- Issues: hardcoded error messages, no rate limiting on unauthenticated APIs, raw SQL in top5_workouts
- Output: `docs/03-analysis/schemas.analysis.md`

## Common Patterns
- Error messages should go to `error_message_commons.py` not inline strings
- KST offset `timedelta(hours=9)` used as magic number throughout codebase
- `os.getenv()` + Pydantic Settings dual usage in configs.py (known issue #12)
- ORM query style: project uses SQLAlchemy 2.0 `select()` style predominantly
