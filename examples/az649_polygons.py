"""
Fetch all mapunit polygons for NRCS survey area AZ649.

Run with:
    python examples/az649_polygons.py
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from nrcs_wss import WebSoilServiceClient
from nrcs_wss.exceptions import HTTPStatusError


def main() -> None:
    with WebSoilServiceClient() as client:
        rows = client.run_tabular_query(
            """
            SELECT DISTINCT mu.mukey
            FROM legend AS l
            JOIN mapunit AS mu ON mu.lkey = l.lkey
            WHERE l.areasymbol = 'AZ649'
            """
        )
        mukeys = [row[0] for row in rows]
        print(f"Found {len(mukeys)} mapunit keys in AZ649")

        try:
            gml_xml = client.mapunit_polygons(mukeys, output_format="GML2")
        except HTTPStatusError as exc:
            print(f"Unable to download polygons for AZ649: {exc}")
        else:
            print(f"Retrieved {len(gml_xml)} characters of GML for AZ649")


if __name__ == "__main__":
    main()
