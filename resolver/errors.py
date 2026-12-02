class ResolverError(Exception):
    """Base exception for expected resolver failures."""


class InvalidURL(ResolverError):
    """The input URL is malformed or uses an unsupported scheme."""


class UnsafeDestination(ResolverError):
    """The URL resolves to a local or private network destination."""


class RedirectLimitExceeded(ResolverError):
    """The redirect chain exceeded the configured limit."""
