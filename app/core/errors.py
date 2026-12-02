class AppError(Exception):
    status_code = 500

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class MatchNotFoundError(AppError):
    status_code = 404


class PlayerNotFoundError(AppError):
    status_code = 404


class AmbiguousPlayerError(AppError):
    status_code = 409


class DataSourceError(AppError):
    status_code = 502


class LLMNotConfiguredError(AppError):
    status_code = 503


class LLMError(AppError):
    status_code = 502
