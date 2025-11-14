"""Utility data models used by the Web Soil Service client."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Sequence


@dataclass(frozen=True)
class BoundingBox:
    """Represents an axis-aligned bounding box in a spatial reference system."""

    minx: float
    miny: float
    maxx: float
    maxy: float
    srid: int = 4326

    def __post_init__(self) -> None:
        minx, miny, maxx, maxy = self.minx, self.miny, self.maxx, self.maxy
        if minx >= maxx or miny >= maxy:
            raise ValueError("BoundingBox min values must be less than max values")

    @property
    def width(self) -> float:
        return self.maxx - self.minx

    @property
    def height(self) -> float:
        return self.maxy - self.miny

    def as_tuple(self) -> tuple[float, float, float, float]:
        """Return the bounding box as an (minx, miny, maxx, maxy) tuple."""
        return (self.minx, self.miny, self.maxx, self.maxy)

    def to_wkt_envelope(self) -> str:
        """Return a WKT POLYGON that represents the bounding box."""
        minx, miny, maxx, maxy = self.as_tuple()
        coords = [
            (minx, miny),
            (maxx, miny),
            (maxx, maxy),
            (minx, maxy),
            (minx, miny),
        ]
        coord_str = ", ".join(f"{x} {y}" for x, y in coords)
        return f"POLYGON(({coord_str}))"

    @classmethod
    def from_center(cls, center_x: float, center_y: float, width: float, height: float, srid: int = 4326) -> "BoundingBox":
        if width <= 0 or height <= 0:
            raise ValueError("Width and height must be positive")
        half_w = width / 2.0
        half_h = height / 2.0
        return cls(center_x - half_w, center_y - half_h, center_x + half_w, center_y + half_h, srid=srid)


@dataclass
class MapUnitQuery:
    """Represents a filtered set of mapunit keys and desired attributes."""

    mapunit_keys: Sequence[str]
    columns: Sequence[str] = field(default_factory=lambda: ("mukey", "muname", "musym"))

    def format_in_clause(self) -> str:
        if not self.mapunit_keys:
            raise ValueError("mapunit_keys cannot be empty")
        escaped = ", ".join(f"'{key}'" for key in self.mapunit_keys)
        return f"({escaped})"

    def select_columns(self) -> str:
        if not self.columns:
            raise ValueError("columns cannot be empty")
        return ", ".join(self.columns)

    @classmethod
    def from_iterable(cls, mapunit_keys: Iterable[str], columns: Sequence[str] | None = None) -> "MapUnitQuery":
        keys: List[str] = [key for key in mapunit_keys if key]
        if not keys:
            raise ValueError("mapunit_keys cannot be empty")
        if columns is None:
            return cls(mapunit_keys=keys)
        return cls(mapunit_keys=keys, columns=columns)
