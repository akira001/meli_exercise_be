import logging
from http import HTTPStatus

from starlette.responses import JSONResponse

from src.core.commons.error_code import ErrorCode
from src.core.commons.response_commons import CommonResponse, Message
from src.core.exception.application_exceptions import (
    AccountDeactivatedException,
    ApiKeyValidationException,
    ApplicationException,
    AuthenticationException,
    GeneralException,
    InvalidRefreshTokenException,
    InvalidSessionException,
    NoDataException,
    NotFoundException,
    PermissionDeniedException,
    RefreshTokenExpiredException,
    UnsupportedMediaTypeException,
    ValidationException,
    WrongOtpException,
    WRSException,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def handle_application_exception(request, exc):
    logger.error("Application error: %s", exc.message)
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})


async def handle_general_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(status_code=HTTPStatus.INTERNAL_SERVER_ERROR, description=exc.message, code=ErrorCode.NO_DATA)


async def handle_no_data_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(status_code=HTTPStatus.BAD_REQUEST, description=exc.message, code=ErrorCode.NO_DATA)


async def handle_authentication_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(
        status_code=HTTPStatus.UNAUTHORIZED, description=exc.message, code=ErrorCode.APPLICATION_EXCEPTION
    )


async def handle_validation_exception(request, exc):
    logger.error(exc.message)
    error_code = getattr(exc, "error_code", None) or ErrorCode.APPLICATION_EXCEPTION
    return _create_json_response(status_code=HTTPStatus.BAD_REQUEST, description=exc.message, code=error_code)


async def handle_account_deactivate_exception(request, exc):
    logger.error(exc.message)
    error_code = getattr(exc, "error_code", None) or ErrorCode.APPLICATION_EXCEPTION
    return _create_json_response(status_code=HTTPStatus.FORBIDDEN, description=exc.message, code=error_code)


async def handle_permission_denied_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(status_code=HTTPStatus.FORBIDDEN, description=exc.message, code=ErrorCode.APPLICATION_EXCEPTION)


async def handle_wrong_otp_exception(request, exc):
    logger.error(exc.message)
    error_code = getattr(exc, "error_code", None) or ErrorCode.APPLICATION_EXCEPTION
    return _create_json_response(status_code=HTTPStatus.BAD_REQUEST, description=exc.message, code=error_code)


async def handle_not_found_exception(request, exc):
    logger.error(exc.message)
    error_code = getattr(exc, "error_code", None) or ErrorCode.APPLICATION_EXCEPTION
    return _create_json_response(status_code=HTTPStatus.NOT_FOUND, description=exc.message, code=error_code)


async def handle_invalid_refresh_token_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(
        status_code=HTTPStatus.BAD_REQUEST, description=exc.message, code=ErrorCode.APPLICATION_EXCEPTION
    )


async def handle_refresh_token_expired_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(
        status_code=HTTPStatus.UNAUTHORIZED, description=exc.message, code=ErrorCode.APPLICATION_EXCEPTION
    )


async def handle_wrs_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(
        status_code=HTTPStatus.BAD_GATEWAY, description=exc.message, code=ErrorCode.APPLICATION_EXCEPTION
    )


async def handle_unsupported_media_type_exception(request, exc):
    logger.error(exc.message)
    return _create_json_response(
        status_code=HTTPStatus.BAD_REQUEST,
        description=exc.message,
        code=ErrorCode.APPLICATION_EXCEPTION,
    )


async def handle_invalid_session_exception(request, exc):
    logger.error(exc.message)
    error_code = getattr(exc, "error_code", None) or ErrorCode.APPLICATION_EXCEPTION
    return _create_json_response(status_code=HTTPStatus.UNAUTHORIZED, description=exc.message, code=error_code)


async def handle_api_key_validation_exception(request, exc):
    logger.error(exc.message)
    error_code = getattr(exc, "error_code", None) or ErrorCode.APPLICATION_EXCEPTION
    return _create_json_response(status_code=HTTPStatus.UNAUTHORIZED, description=exc.message, code=error_code)


def _create_json_response(status_code, description, code):
    return JSONResponse(
        status_code=status_code,
        content=CommonResponse(message=Message(description=description, code=code), data=None, success=False).model_dump(),
    )


def register_exception_handlers(app):
    app.add_exception_handler(ApplicationException, handle_application_exception)
    app.add_exception_handler(GeneralException, handle_general_exception)
    app.add_exception_handler(NoDataException, handle_no_data_exception)
    app.add_exception_handler(AuthenticationException, handle_authentication_exception)
    app.add_exception_handler(ValidationException, handle_validation_exception)
    app.add_exception_handler(AccountDeactivatedException, handle_account_deactivate_exception)
    app.add_exception_handler(PermissionDeniedException, handle_permission_denied_exception)
    app.add_exception_handler(WrongOtpException, handle_wrong_otp_exception)
    app.add_exception_handler(NotFoundException, handle_not_found_exception)
    app.add_exception_handler(InvalidRefreshTokenException, handle_invalid_refresh_token_exception)
    app.add_exception_handler(RefreshTokenExpiredException, handle_refresh_token_expired_exception)
    app.add_exception_handler(WRSException, handle_wrs_exception)
    app.add_exception_handler(UnsupportedMediaTypeException, handle_unsupported_media_type_exception)
    app.add_exception_handler(InvalidSessionException, handle_invalid_session_exception)
    app.add_exception_handler(ApiKeyValidationException, handle_api_key_validation_exception)
