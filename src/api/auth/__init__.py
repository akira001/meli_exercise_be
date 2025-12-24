from src.api.auth.schemas.auth_schemas import CurrentUser


def create_access_payload(user_payload: CurrentUser, access_exp, session_id: str | None) -> dict:
    access_payload = {
        **user_payload.model_dump(by_alias=True),
        "exp": int(access_exp.timestamp()),
    }
    if session_id is not None:
        access_payload["sessionId"] = session_id

    return access_payload


def create_refresh_payload(user_id, tenant_id, new_refresh_exp, session_id: str | None) -> dict:
    refresh_payload = {
        "userId": user_id,
        "tenantId": tenant_id,
        "type": "refresh",
        "exp": int(new_refresh_exp.timestamp()),
    }
    if session_id is not None:
        refresh_payload["sessionId"] = session_id

    return refresh_payload
