from .client import Searlo
from .exceptions import (
    SearloAPIError,
    SearloAuthError,
    SearloError,
    SearloInsufficientCreditsError,
    SearloRateLimitError,
)

__version__ = "0.2.0"

__all__ = [
    "Searlo",
    "SearloError",
    "SearloAPIError",
    "SearloAuthError",
    "SearloInsufficientCreditsError",
    "SearloRateLimitError",
]


def __getattr__(name):
    # Lazy-load SearloSearchTool so `import searlo` never requires langchain.
    if name == "SearloSearchTool":
        from .langchain_tool import SearloSearchTool

        return SearloSearchTool
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
