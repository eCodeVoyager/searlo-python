class SearloError(Exception):
    """Base exception for all Searlo SDK errors."""


class SearloAPIError(SearloError):
    """The API responded with an error (4xx/5xx).

    Attributes:
        status_code: HTTP status.
        code: the stable code: a name ("VALIDATION_ERROR", "AT_CAPACITY", ...)
            or, on rate limits, a number (4201-4208).
        code_name: the name of a numeric code (4203 -> "CONCURRENCY_LIMIT").
        error_code: the finer reason when there is one ("invalid_api_key", ...).
        request_id: quote it to support, or paste it into the dashboard's
            Activity search.
        retryable / retry_after: whether the same call can succeed later and
            how many seconds to wait.
        body: the full JSON body the API answered.
    """

    def __init__(
        self,
        message,
        status_code=None,
        retryable=False,
        error_code=None,
        code=None,
        code_name=None,
        request_id=None,
        retry_after=None,
        body=None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable
        self.error_code = error_code
        self.code = code if code is not None else error_code
        self.code_name = code_name
        self.request_id = request_id
        self.retry_after = retry_after
        self.body = body


class SearloAuthError(SearloAPIError):
    """Missing or invalid API key (401)."""


class SearloInsufficientCreditsError(SearloAPIError):
    """Account balance too low to complete the request (402)."""


class SearloRateLimitError(SearloAPIError):
    """Rate limit exceeded (429)."""
