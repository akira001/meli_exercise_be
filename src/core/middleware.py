from fastapi import Request
from fastapi.openapi.models import Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

MELI = "7f1b6bc0-8a3b-445a-90ed-a3c8973cfec7"


class TenantValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:

        api_key = request.headers.get("x-api-key", MELI)
        request.state.api_key = api_key

        response = await call_next(request)
        return response
