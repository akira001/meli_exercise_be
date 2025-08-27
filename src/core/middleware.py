from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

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
