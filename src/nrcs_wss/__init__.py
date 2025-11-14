"""
NRCS Web Soil Service Python client.

The package exposes :class:`WebSoilServiceClient` plus a few helper dataclasses
and exceptions for building Soil Data Access requests.
"""

from .client import WebSoilServiceClient, SoilDataQuery
from .models import BoundingBox, MapUnitQuery
from .exceptions import NRCSServiceError, TransportError, ResponseDecodeError

__all__ = [
    "WebSoilServiceClient",
    "SoilDataQuery",
    "BoundingBox",
    "MapUnitQuery",
    "NRCSServiceError",
    "TransportError",
    "ResponseDecodeError",
]
