class CliError(Exception):
    exit_code = 1
    code = "error"


class ApiError(CliError):
    exit_code = 1
    code = "api_error"


class UsageError(CliError):
    exit_code = 2
    code = "usage_error"


class AuthError(CliError):
    exit_code = 3
    code = "not_authenticated"


class SessionError(CliError):
    exit_code = 3
    code = "not_authenticated"
