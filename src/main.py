from fastapi import FastAPI

from src.api.auth.routes import auth_routes
from src.api.v1.exercise.routes import exercise_routes
from src.api.v1.history.routes import history_route
from src.api.v1.step.routes import step_route
from src.api.v1.summary.routes import summary_route
from src.api.v1.workout.routes import (
    bodypart_route,
    equipment_route,
    routine_route,
    sign_cookies_route,
    treatment_route,
    workout_route,
)
from src.core.constants.path_constants import API, MELI
from src.core.exception.exception_handler import register_exception_handlers
from src.core.middleware import TenantValidationMiddleware

app = FastAPI(docs_url="/api/docs", openapi_url="/api/docs/openapi.json")

app.add_middleware(TenantValidationMiddleware)

register_exception_handlers(app)

app.include_router(auth_routes.router, prefix=API + MELI)
app.include_router(exercise_routes.router, prefix=API + MELI)

app.include_router(routine_route.router, prefix=API + MELI)
app.include_router(workout_route.router, prefix=API + MELI)
app.include_router(bodypart_route.router, prefix=API + MELI)
app.include_router(sign_cookies_route.router, prefix=API + MELI)
app.include_router(treatment_route.router, prefix=API + MELI)
app.include_router(equipment_route.router, prefix=API + MELI)
app.include_router(history_route.router, prefix=API + MELI)
app.include_router(step_route.router, prefix=API + MELI)
app.include_router(summary_route.router, prefix=API + MELI)
