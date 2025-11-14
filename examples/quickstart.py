"""
Quick-start example that mirrors the README snippet.

Run with:
    python examples/quickstart.py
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
    client = WebSoilServiceClient()

    components = client.run_tabular_query(
        """
        SELECT TOP 5 l.areasymbol, mu.muname, c.compname
        FROM legend AS l
        JOIN mapunit AS mu ON mu.lkey = l.lkey
        JOIN component AS c ON c.mukey = mu.mukey
        """
    )
    print("Sample components:")
    for areasymbol, muname, compname in components:
        print(f"{areasymbol}: {muname} - {compname}")

    try:
        xml = client.mapunit_polygons(["462931", "462932"])
    except HTTPStatusError as exc:
        print(f"Skipping polygon download: {exc}")
    else:
        print(f"Fetched {len(xml)} characters of GML data for two mapunits.")


if __name__ == "__main__":
    main()
