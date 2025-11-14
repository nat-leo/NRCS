# NRCS Web Soil Service Client

Python interface for the USDA Natural Resources Conservation Service (NRCS) Web Soil Service (Soil Data Access). The package exposes a light wrapper around the tabular and spatial endpoints so scripts can request soil attributes without juggling HTTP boilerplate.

## Installation

```bash
pip install nrcs-wss
```

## Quick start

```python
from nrcs_wss import WebSoilServiceClient
from nrcs_wss.exceptions import HTTPStatusError

client = WebSoilServiceClient()

# Run a SQL query against the Soil Data Access tabular service
components = client.run_tabular_query(
    """
    SELECT TOP 5 l.areasymbol, mu.muname, c.compname
    FROM legend AS l
    JOIN mapunit AS mu ON mu.lkey = l.lkey
    JOIN component AS c ON c.mukey = mu.mukey
    """
)

for areasymbol, muname, compname in components:
    print(f"{areasymbol}: {muname} - {compname}")

# Download mapunit polygons for specific keys (wrap in try/except because the
# NRCS WFS endpoint occasionally rejects requests)
try:
    xml = client.mapunit_polygons(["462931", "462932"])
except HTTPStatusError as exc:
    print(f"Skipping polygon download: {exc}")
else:
    print(f"Fetched {len(xml)} characters of GML data")
```

### Example: download all mapunit polygons for an area symbol

```python
from nrcs_wss import WebSoilServiceClient

with WebSoilServiceClient() as client:
    # First fetch the mapunit keys for the Phoenix, AZ survey area
    rows = client.run_tabular_query(
        """
        SELECT DISTINCT mu.mukey
        FROM legend AS l
    JOIN mapunit AS mu ON mu.lkey = l.lkey
    WHERE l.areasymbol = 'AZ649'
    """
)
    mukeys = [row[0] for row in rows]  # SDA returns values as positional lists

    # Use the spatial WFS helper to request all of the polygons
    gml_xml = client.mapunit_polygons(mukeys, output_format="GML2")

print(f"Retrieved {len(mukeys)} polygons for AZ649")
```

See the `examples/` directory for runnable copies of these snippets:

- `python examples/quickstart.py`
- `python examples/az649_polygons.py`

> **Note:** SDA JSON responses return rows as lists without column names. Index into each row according to the order of your `SELECT` columns (e.g., `row[0]` is the first selected column). The spatial (WFS) endpoint can intermittently return 400-series errors; catch `HTTPStatusError` and/or point `WebSoilServiceClient(spatial_url=...)` at an alternative USDA endpoint if needed.

## Features

- High-level tabular query helper that unwraps the SDA `Table` response.
- Spatial query builder for bounding boxes or specific mapunit keys via WFS.
- Small dataclasses (`BoundingBox`, `MapUnitQuery`, `SoilDataQuery`) to make building requests type-safe.
- Custom exceptions to distinguish HTTP/transport errors from response parsing issues.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .[dev]
pytest
```

Because the NRCS endpoints are public Internet services, tests mock HTTP requests and run offline by default. Configure proxies or inject a custom `requests.Session` instance if your environment needs it.

[List of Available Web Services](https://sdmdataaccess.nrcs.usda.gov/WebServiceHelp.aspx)