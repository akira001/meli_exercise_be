from fastapi import FastAPI
from src.api.auth.routes import auth_routes
from src.api.v1.exercise.routes import exercise_routes
from src.api.v1.workout.routes import workout_route, bodypart_route, sign_cookies_route, routine_route
from src.core.constants.path_constants import API, MELI
from src.core.middleware import TenantValidationMiddleware


app = FastAPI(docs_url="/api/docs", openapi_url="/api/docs/openapi.json")

app.add_middleware(TenantValidationMiddleware)

app.include_router(auth_routes.router, prefix=API+MELI)
app.include_router(exercise_routes.router, prefix=API+MELI)

app.include_router(routine_route.router, prefix=API+MELI)
app.include_router(workout_route.router, prefix=API+MELI)
app.include_router(bodypart_route.router, prefix=API+MELI)
app.include_router(sign_cookies_route.router, prefix=API+MELI)
