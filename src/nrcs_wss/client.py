"""High level Python client for the NRCS Web Soil Service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, Mapping, MutableMapping, Optional, Sequence

import requests
from requests import Response, Session

from .exceptions import HTTPStatusError, NRCSServiceError, ResponseDecodeError, TransportError
from .models import BoundingBox, MapUnitQuery

TABULAR_ENDPOINT = "https://sdmdataaccess.sc.egov.usda.gov/Tabular/post.rest"
SPATIAL_ENDPOINT = "https://sdmdataaccess.sc.egov.usda.gov/Spatial/SDM.wfs"


@dataclass(frozen=True)
class SoilDataQuery:
    """Represents a Soil Data Access SQL query payload."""

    sql: str
    format: str = "JSON"

    def __post_init__(self) -> None:
        sql = self.sql.strip()
        if not sql:
            raise ValueError("NRCS queries require a non-empty SQL string")
        fmt = self.format.upper()
        allowed = {"JSON", "XML", "CSV"}
        if fmt not in allowed:
            raise ValueError(f"format must be one of {sorted(allowed)}")
        object.__setattr__(self, "sql", sql)
        object.__setattr__(self, "format", fmt)

    def to_payload(self) -> Dict[str, str]:
        return {"format": self.format, "query": self.sql}


class WebSoilServiceClient:
    """Simple wrapper around the NRCS Web Soil Service endpoints."""

    def __init__(
        self,
        *,
        tabular_url: str = TABULAR_ENDPOINT,
        spatial_url: str = SPATIAL_ENDPOINT,
        timeout: int = 30,
        session: Optional[Session] = None,
    ) -> None:
        self.tabular_url = tabular_url
        self.spatial_url = spatial_url
        self.timeout = timeout
        self._session = session or requests.Session()

    @property
    def session(self) -> Session:
        return self._session

    def close(self) -> None:
        """Close the underlying session."""
        self._session.close()

    def __enter__(self) -> "WebSoilServiceClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # Tabular SDA helpers -------------------------------------------------
    def run_tabular_query(self, query: SoilDataQuery | str, *, raw: bool = False) -> Any:
        """Execute an SDA SQL query against the tabular endpoint."""
        if isinstance(query, str):
            query = SoilDataQuery(query)

        payload = query.to_payload()
        response = self._post(self.tabular_url, json=payload)

        if query.format.startswith("JSON"):
            try:
                data = response.json()
            except ValueError as exc:
                raise ResponseDecodeError("Could not decode JSON response") from exc
        else:
            data = response.text

        if raw:
            return data

        if isinstance(data, Mapping) and "Table" in data:
            return data["Table"]
        return data

    def describe_table(self, table_name: str) -> Any:
        """Fetch metadata for a tabular table."""
        sql = (
            "SELECT columnname, columntitle, dataType, columnhelp "
            "FROM sda_metadata_columns WHERE LOWER(tablename) = LOWER('{table}')"
        ).format(table=table_name)
        return self.run_tabular_query(sql)

    def fetch_mapunits(self, mapunit: MapUnitQuery | Sequence[str]) -> Any:
        """Return mapunit attributes for the provided keys."""
        if isinstance(mapunit, MapUnitQuery):
            query = mapunit
        else:
            query = MapUnitQuery.from_iterable(mapunit)

        sql = f"SELECT {query.select_columns()} FROM mapunit WHERE mukey IN {query.format_in_clause()}"
        return self.run_tabular_query(sql)

    def list_component_textures(self, mukey: str) -> Any:
        """Return texture groupings for a single mapunit key."""
        query = SoilDataQuery(
            f"""
            SELECT
                mu.mukey,
                compname,
                texture,
                texturemod,
                hzdept_r,
                hzdepb_r
            FROM mapunit AS mu
            INNER JOIN component AS comp ON comp.mukey = mu.mukey
            INNER JOIN chorizon AS hz ON hz.cokey = comp.cokey
            WHERE mu.mukey = '{mukey}'
            ORDER BY compname, hzdept_r
            """,
        )
        return self.run_tabular_query(query)

    # Spatial helpers -----------------------------------------------------
    def spatial_query(
        self,
        bbox: BoundingBox,
        *,
        typename: str = "mapunitpoly",
        output_format: str = "GML2",
        max_features: int = 1000,
        extra_params: Optional[Mapping[str, str]] = None,
    ) -> str:
        """Execute a WFS spatial query against the NRCS service."""
        if max_features <= 0:
            raise ValueError("max_features must be positive")
        params: MutableMapping[str, str] = {
            "SERVICE": "WFS",
            "VERSION": "1.1.0",
            "REQUEST": "GetFeature",
            "TYPENAME": typename,
            "SRSNAME": f"EPSG:{bbox.srid}",
            "BBOX": ",".join(str(value) for value in bbox.as_tuple()) + f",EPSG:{bbox.srid}",
            "OUTPUTFORMAT": output_format,
            "MAXFEATURES": str(max_features),
        }
        if extra_params:
            params.update(extra_params)

        response = self._get(self.spatial_url, params=params)
        return response.text

    def mapunit_polygons(
        self,
        mapunit_keys: Iterable[str],
        *,
        srid: int = 4326,
        output_format: str = "GML2",
    ) -> str:
        """Retrieve mapunit polygons for specific keys."""
        keys = [key for key in mapunit_keys if key]
        if not keys:
            raise ValueError("mapunit_keys cannot be empty")
        params = {
            "SERVICE": "WFS",
            "VERSION": "1.1.0",
            "REQUEST": "GetFeature",
            "TYPENAME": "mapunitpoly",
            "SRSNAME": f"EPSG:{srid}",
            "OUTPUTFORMAT": output_format,
            "FILTER": self._build_mukey_filter(keys),
        }
        response = self._get(self.spatial_url, params=params)
        return response.text

    # Internal request helpers -------------------------------------------
    def _post(self, url: str, *, json: Optional[Dict[str, Any]] = None) -> Response:
        try:
            response = self._session.post(url, json=json, timeout=self.timeout)
        except requests.RequestException as exc:
            raise TransportError(f"Unable to reach {url}") from exc
        self._validate_status(response)
        return response

    def _get(self, url: str, *, params: Optional[Mapping[str, str]] = None) -> Response:
        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
        except requests.RequestException as exc:
            raise TransportError(f"Unable to reach {url}") from exc
        self._validate_status(response)
        return response

    @staticmethod
    def _validate_status(response: Response) -> None:
        if response.status_code >= 400:
            raise HTTPStatusError(f"NRCS service returned {response.status_code}: {response.text[:200]}")

    @staticmethod
    def _build_mukey_filter(keys: Sequence[str]) -> str:
        values = "".join(f"<PropertyIsEqualTo><PropertyName>mukey</PropertyName><Literal>{key}</Literal></PropertyIsEqualTo>" for key in keys)
        return f"<Filter><Or>{values}</Or></Filter>"
