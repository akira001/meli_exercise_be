from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import INVALID_API_KEY
from src.core.commons.response_commons import CommonResponse, Message
from src.core.configs import settings
from src.core.constants.path_constants import API, EXTERNAL
from src.core.exception.application_exceptions import ApiKeyValidationException

MELI = "7f1b6bc0-8a3b-445a-90ed-a3c8973cfec7"
ROOT = "0521c784-3e41-4669-a5ec-dc43d0727c08"


class UserValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        header_api_key = request.headers.get("x-api-key")

        if header_api_key:
            tenant_key = header_api_key
        else:
            tenant_key = MELI

        request.state.api_key = tenant_key
        return await call_next(request)


class AgencyValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        request.state.api_key = ROOT
        return await call_next(request)


class ServiceValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        header_api_key = request.headers.get("x-api-key")

        if header_api_key:
            tenant_key = header_api_key
        else:
            tenant_key = MELI

        request.state.api_key = tenant_key
        return await call_next(request)


class ExternalValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        try:
            if request.url.path.startswith(API + EXTERNAL):
                api_key = request.headers.get("X-API-Key")
                external_key = settings.EXTERNAL_API_KEY
                if api_key != external_key:
                    raise ApiKeyValidationException(message=INVALID_API_KEY, error_code=ErrorCode.INVALID_API_KEY)

                request.state.api_key = api_key
        except ApiKeyValidationException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content=CommonResponse(
                    message=Message(description=exc.message, code=exc.error_code), data=None, success=False
                ).model_dump(),
            )
        return await call_next(request)
