from fastapi import HTTPException, Request
from fastapi.openapi.models import Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint


class TenantValidationMiddleware(BaseHTTPMiddleware):

    def __init__(self, app):
        super().__init__(app)


    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:

        tenant_id = request.headers.get("tenant-id", "7f1b6bc0-8a3b-445a-90ed-a3c8973cfec7")
        request.state.tenant_id = tenant_id

        response = await call_next(request)
        return response