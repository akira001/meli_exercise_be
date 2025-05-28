from fastapi import FastAPI
from src.api.auth.routes import auth_routes
from src.core.constants.path_constants import API, MELI
from src.core.middleware import TenantValidationMiddleware


app = FastAPI()

app.add_middleware(TenantValidationMiddleware)

app.include_router(auth_routes.router, prefix=API+MELI)
