class KrillError(Exception):
    """Base error shown to the user without a traceback."""


class AuthenticationError(KrillError):
    """No credential source could authenticate the request."""


class ApiError(KrillError):
    """Krill returned an unusable response."""
