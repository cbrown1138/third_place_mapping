"""Download third places in and around Harris County from the Overpass API.

Runs one Overpass query per TPI category, using every tag in
data/reference/osm_tag_taxonomy.csv, over the bounding box of the TIGER 2020
Harris County outline plus a small buffer. Places are clipped to the county in
Phase 2 (clean_places.py), so the clip uses the same boundary as the tracts.

Each response is saved unchanged to data/raw/osm/<pull date>/<category>.json,
with manifest.json recording the queries, the OSM data timestamp and counts.
Existing category files for the same date are skipped, so a failed run can be
resumed.

Usage: python scripts/fetch_osm_places.py [--date YYYY-MM-DD]
"""

import argparse
import datetime as dt
import json
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "data" / "reference" / "osm_tag_taxonomy.csv"
BOUNDARIES = ROOT / "data" / "interim" / "boundaries.gpkg"
RAW_OSM = ROOT / "data" / "raw" / "osm"

ENDPOINT = "https://overpass-api.de/api/interpreter"
HEADERS = {"User-Agent": "third-place-mapping/0.1 (research; python-requests)"}
BUFFER_DEG = 0.01  # about 1 km
TIMEOUT_S = 300
PAUSE_S = 10
RETRIES = 4


def county_bbox() -> tuple[float, float, float, float]:
    county = gpd.read_file(BOUNDARIES, layer="county")
    west, south, east, north = (float(v) for v in county.total_bounds)
    return (
        round(south - BUFFER_DEG, 4),
        round(west - BUFFER_DEG, 4),
        round(north + BUFFER_DEG, 4),
        round(east + BUFFER_DEG, 4),
    )


def build_query(tags: pd.DataFrame, bbox: tuple[float, ...]) -> str:
    box = ",".join(str(v) for v in bbox)
    lines = [f'  nwr["{r.tag_key}"="{r.tag_value}"]({box});' for r in tags.itertuples()]
    return f"[out:json][timeout:{TIMEOUT_S}];\n(\n" + "\n".join(lines) + "\n);\nout center tags;"


def run_query(query: str) -> dict:
    for attempt in range(1, RETRIES + 1):
        try:
            resp = requests.post(
                ENDPOINT, data={"data": query}, headers=HEADERS, timeout=TIMEOUT_S + 60
            )
            if resp.status_code in (429, 504):
                raise requests.HTTPError(f"HTTP {resp.status_code}")
            resp.raise_for_status()
            data = resp.json()
            remark = data.get("remark", "")
            if "runtime error" in remark or "timed out" in remark:
                raise RuntimeError(remark)
            return data
        except (requests.RequestException, RuntimeError, ValueError) as err:
            wait = 30 * attempt
            print(f"    attempt {attempt} failed ({err}); waiting {wait}s")
            time.sleep(wait)
    raise SystemExit("Overpass query failed after retries")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=dt.date.today().isoformat())
    args = parser.parse_args()

    out_dir = RAW_OSM / args.date
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    taxonomy = pd.read_csv(TAXONOMY)
    bbox = county_bbox()
    manifest.update(
        {
            "endpoint": ENDPOINT,
            "bbox_south_west_north_east": bbox,
            "taxonomy_file": str(TAXONOMY.relative_to(ROOT)),
            "categories": manifest.get("categories", {}),
        }
    )
    print(f"bbox (S,W,N,E): {bbox}")

    for category, tags in taxonomy.groupby("tpi_category", sort=False):
        path = out_dir / f"{category}.json"
        if path.exists():
            print(f"{category}: already downloaded, skipping")
            continue
        query = build_query(tags, bbox)
        print(f"{category}: querying {len(tags)} tags")
        started = dt.datetime.now(dt.timezone.utc)
        data = run_query(query)
        path.write_text(json.dumps(data))

        elements = data.get("elements", [])
        by_type = pd.Series([e["type"] for e in elements]).value_counts().to_dict()
        manifest["categories"][category] = {
            "file": path.name,
            "tags": [f"{r.tag_key}={r.tag_value}" for r in tags.itertuples()],
            "query": query,
            "requested_utc": started.isoformat(timespec="seconds"),
            "osm_base_timestamp": data.get("osm3s", {}).get("timestamp_osm_base"),
            "elements": len(elements),
            "by_type": by_type,
        }
        manifest_path.write_text(json.dumps(manifest, indent=2))
        print(f"    {len(elements)} elements {by_type}")
        time.sleep(PAUSE_S)

    total = sum(c["elements"] for c in manifest["categories"].values())
    print(f"Total elements: {total:,} in {out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
