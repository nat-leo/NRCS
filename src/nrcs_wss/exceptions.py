"""Custom exception hierarchy for the NRCS Web Soil Service client."""


class NRCSServiceError(RuntimeError):
    """Base class for errors raised by the NRCS client."""


class TransportError(NRCSServiceError):
    """Raised when the underlying HTTP transport fails."""


class HTTPStatusError(NRCSServiceError):
    """Raised when the NRCS API returns an HTTP error status."""


class ResponseDecodeError(NRCSServiceError):
    """Raised when a response body cannot be decoded into the expected shape."""
