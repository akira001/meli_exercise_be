from fastapi import FastAPI
from src.api.auth.routes import auth_routes
from src.api.v1.exercise.routes import exercise_routes
from src.core.constants.path_constants import API, MELI
from src.core.middleware import TenantValidationMiddleware


app = FastAPI(docs_url="/api/docs", openapi_url="/api/docs/openapi.json")

app.add_middleware(TenantValidationMiddleware)

app.include_router(auth_routes.router, prefix=API+MELI)
app.include_router(exercise_routes.router, prefix=API+MELI)
