from http import HTTPStatus


class ApplicationException(Exception):
    def __init__(self, message: str, status_code: int):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class GeneralException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.INTERNAL_SERVER_ERROR)


class AuthenticationException(ApplicationException):
    def __init__(self):
        super().__init__(HTTPStatus.UNAUTHORIZED.phrase, status_code=HTTPStatus.UNAUTHORIZED)


class NoDataException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.BAD_REQUEST)


class ValidationException(ApplicationException):
    def __init__(self, message: str, error_code: int = None):
        super().__init__(message, status_code=HTTPStatus.BAD_REQUEST)
        self.error_code = error_code


class AccountDeactivatedException(ApplicationException):
    def __init__(self, message: str, error_code: int = None):
        super().__init__(message, status_code=HTTPStatus.FORBIDDEN)
        self.error_code = error_code


class PermissionDeniedException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.FORBIDDEN)


class WrongOtpException(ApplicationException):
    def __init__(self, message: str, error_code: int = None):
        super().__init__(message, status_code=HTTPStatus.BAD_REQUEST)
        self.error_code = error_code


class NotFoundException(ApplicationException):
    def __init__(self, message: str, error_code: int = None):
        super().__init__(message, status_code=HTTPStatus.NOT_FOUND)
        self.error_code = error_code


class InvalidRefreshTokenException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.BAD_REQUEST)


class RefreshTokenExpiredException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.UNAUTHORIZED)


class WRSException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.BAD_GATEWAY)


class UnsupportedMediaTypeException(ApplicationException):
    def __init__(self, message: str):
        super().__init__(message, status_code=HTTPStatus.BAD_REQUEST)


class InvalidSessionException(ApplicationException):
    def __init__(self, message: str, error_code: int = None):
        super().__init__(message, status_code=HTTPStatus.UNAUTHORIZED)
        self.error_code = error_code


class ApiKeyValidationException(ApplicationException):
    def __init__(self, message: str, error_code: int = None):
        super().__init__(message, status_code=HTTPStatus.UNAUTHORIZED)
        self.error_code = error_code
