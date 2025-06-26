import json
from http import HTTPStatus

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from src.core.constants.path_constants import REQUEST_OTP

MELI = "7f1b6bc0-8a3b-445a-90ed-a3c8973cfec7"
ROOT = "0521c784-3e41-4669-a5ec-dc43d0727c08"


class TenantValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        header_api_key = request.headers.get("x-api-key")

        if header_api_key:
            tenant_key = header_api_key
        else:
            if request.url.path.endswith(REQUEST_OTP) and request.method == "POST":
                body_bytes = await request.body()
                try:
                    body = json.loads(body_bytes)
                except json.JSONDecodeError:
                    body = {}

                is_mobile = body.get("isMobile", body.get("is_mobile", False))
                if is_mobile:
                    tenant_key = MELI
                else:
                    return JSONResponse(status_code=HTTPStatus.BAD_REQUEST, content={"detail": "Missing x-api-key for web"})
            else:
                tenant_key = MELI

        request.state.api_key = tenant_key
        return await call_next(request)
