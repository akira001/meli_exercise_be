from fastapi import FastAPI
from src.api.v1.auth.routes import auth_routes
from src.core.constants.path_constants import API, V1

app = FastAPI()
app.include_router(auth_routes.router, prefix=API+V1)