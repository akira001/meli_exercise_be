from fastapi import FastAPI
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware

from src.api.auth.routes import (
    agency_auth_routes,
    service_auth_routes,
    user_auth_routes,
)
from src.api.v1.cms.account.routes import (
    admin_info_routes,
    agency_account_setting_routes,
    service_account_setting_routes,
)
from src.api.v1.cms.service.faq_management.routes import faq_management_routes
from src.api.v1.cms.service.inquiry_management.routes import inquiry_management_routes
from src.api.v1.cms.service.member.routes import (
    member_history_routes,
    member_setting_routes,
)
from src.api.v1.cms.service.notices.routes import notices_routes
from src.api.v1.exercise.routes import exercise_routes
from src.api.v1.external.routes import channel_route
from src.api.v1.history.routes import history_route
from src.api.v1.more.routes import (
    faq_route,
    inquiry_route,
    notification_route,
    ongoing_program_route,
)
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
from src.core.configs import settings
from src.core.constants.path_constants import API, EXTERNAL, MELI
from src.core.exception.exception_handler import register_exception_handlers
from src.core.middleware import (
    AgencyValidationMiddleware,
    ExternalValidationMiddleware,
    ServiceValidationMiddleware,
    UserValidationMiddleware,
)
from src.scheduler.config_firebase import initialize_firebase
from src.scheduler.config_scheduler import scheduler

# from scheduler.config_firebase import initialize_firebase
main_app = FastAPI(title="Main Gateway", docs_url=None, redoc_url=None, openapi_url=None)
mobile_app = FastAPI(
    docs_url="/api/docs", openapi_url="/api/docs/openapi.json", middleware=[Middleware(UserValidationMiddleware)]
)

agency_app = FastAPI(docs_url="/docs", openapi_url="/docs/openapi.json", middleware=[Middleware(AgencyValidationMiddleware)])

service_app = FastAPI(docs_url="/docs", openapi_url="/docs/openapi.json", middleware=[Middleware(ServiceValidationMiddleware)])

external_app = FastAPI(docs_url="/docs", openapi_url="/docs/openapi.json", middleware=[Middleware(ExternalValidationMiddleware)])

main_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(agency_app)
register_exception_handlers(service_app)
register_exception_handlers(mobile_app)
register_exception_handlers(external_app)

MOBILE_ROUTES = [
    user_auth_routes,
    exercise_routes,
    history_route,
    summary_route,
    routine_route,
    workout_route,
    bodypart_route,
    sign_cookies_route,
    treatment_route,
    equipment_route,
    step_route,
    ongoing_program_route,
    inquiry_route,
    notification_route,
    faq_route,
]

AGENCY_ROUTES = [agency_auth_routes, agency_account_setting_routes, admin_info_routes]

SERVICE_ROUTES = [
    service_auth_routes,
    service_account_setting_routes,
    member_setting_routes,
    member_history_routes,
    inquiry_management_routes,
    notices_routes,
    admin_info_routes,
    faq_management_routes,
]

EXTERNAL_ROUTES = [channel_route]

for route in MOBILE_ROUTES:
    mobile_app.include_router(route.router, prefix=API + MELI)

for route in AGENCY_ROUTES:
    agency_app.include_router(route.router)

for route in SERVICE_ROUTES:
    service_app.include_router(route.router)

for route in EXTERNAL_ROUTES:
    external_app.include_router(route.router)


initialize_firebase()
scheduler.start()

main_app.mount(API + "/agency", agency_app)
main_app.mount(API + "/service", service_app)
main_app.mount(API + EXTERNAL, external_app)
main_app.mount("/", mobile_app)
