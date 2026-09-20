class SearloError(Exception):
    """Base exception for all Searlo SDK errors."""


class SearloAPIError(SearloError):
    """The API responded with an error (4xx/5xx)."""

    def __init__(self, message, status_code=None, retryable=False, error_code=None):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable
        self.error_code = error_code


class SearloAuthError(SearloAPIError):
    """Missing or invalid API key (401)."""


class SearloInsufficientCreditsError(SearloAPIError):
    """Account balance too low to complete the request (402)."""


class SearloRateLimitError(SearloAPIError):
    """Rate limit exceeded for this API key (429)."""
