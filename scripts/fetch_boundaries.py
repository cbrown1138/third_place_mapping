"""Download and prepare the Harris County boundary layers.

Downloads (skipped if already in data/raw/):
  TIGER/Line 2020 Texas tracts -> data/raw/tiger/tl_2020_48_tract/
  Kinder CTA 2020 boundaries   -> data/raw/kinder/cta2020_boundaries.geojson

Writes data/interim/boundaries.gpkg with three layers, all in EPSG:4326:
  tracts  1,115 Harris County 2020 tracts (geoid, aland, awater, land_sqmi, cta_code)
  ctas    143 Kinder CTAs (cta_code, cta_name, n_tracts, land_sqmi)
  county  Harris County outline, dissolved from the tracts
"""

import io
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "interim" / "boundaries.gpkg"

TIGER_URL = "https://www2.census.gov/geo/tiger/TIGER2020/TRACT/tl_2020_48_tract.zip"
TIGER_DIR = RAW / "tiger" / "tl_2020_48_tract"
CTA_URL = (
    "https://services.arcgis.com/lqRTrQp2HrfnJt8U/arcgis/rest/services/"
    "CTA2020_boundary_Projected_new/FeatureServer/0/query"
)
CTA_FILE = RAW / "kinder" / "cta2020_boundaries.geojson"
XWALK = ROOT / "data" / "reference" / "tract_to_cta.csv"

SQM_PER_SQMI = 2_589_988.110336


def download_tiger() -> None:
    shp = TIGER_DIR / "tl_2020_48_tract.shp"
    if shp.exists():
        return
    print(f"Downloading {TIGER_URL}")
    resp = requests.get(TIGER_URL, timeout=300)
    resp.raise_for_status()
    TIGER_DIR.mkdir(parents=True, exist_ok=True)
    (TIGER_DIR / "tl_2020_48_tract.zip").write_bytes(resp.content)
    zipfile.ZipFile(io.BytesIO(resp.content)).extractall(TIGER_DIR)


def download_ctas() -> None:
    if CTA_FILE.exists():
        return
    print(f"Downloading {CTA_URL}")
    params = {"where": "1=1", "outFields": "*", "outSR": 4326, "f": "geojson"}
    resp = requests.get(CTA_URL, params=params, timeout=120)
    resp.raise_for_status()
    CTA_FILE.parent.mkdir(parents=True, exist_ok=True)
    CTA_FILE.write_bytes(resp.content)


def main() -> None:
    download_tiger()
    download_ctas()

    tracts = gpd.read_file(TIGER_DIR / "tl_2020_48_tract.shp")
    tracts = tracts[tracts["COUNTYFP"] == "201"].rename(
        columns={"GEOID": "geoid", "ALAND": "aland", "AWATER": "awater"}
    )
    tracts = tracts[["geoid", "aland", "awater", "geometry"]].to_crs(4326)
    tracts["land_sqmi"] = tracts["aland"] / SQM_PER_SQMI

    xwalk = pd.read_csv(XWALK, dtype={"geoid": str})[["geoid", "cta_code"]]
    tracts = tracts.merge(xwalk, on="geoid", how="left", validate="1:1")
    assert tracts["cta_code"].notna().all(), "tract missing from tract_to_cta.csv"
    tracts = tracts.sort_values("geoid").reset_index(drop=True)

    ctas = gpd.read_file(CTA_FILE)[["cta_code", "cta_name", "geometry"]].to_crs(4326)
    per_cta = tracts.groupby("cta_code").agg(
        n_tracts=("geoid", "size"), land_sqmi=("land_sqmi", "sum")
    )
    ctas = ctas.merge(per_cta, on="cta_code", how="left", validate="1:1")
    ctas = ctas.sort_values("cta_code").reset_index(drop=True)

    county = tracts.dissolve()[["geometry"]]
    county.insert(0, "geoid", "48201")
    county.insert(1, "name", "Harris County, Texas")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    tracts.to_file(OUT, layer="tracts", driver="GPKG")
    ctas.to_file(OUT, layer="ctas", driver="GPKG")
    county.to_file(OUT, layer="county", driver="GPKG")

    print(f"tracts: {len(tracts)}  ctas: {len(ctas)}  county: {len(county)}")
    print(f"Harris County land area: {tracts['land_sqmi'].sum():,.1f} sq mi")
    print(f"County bounds (lon/lat): {[round(float(v), 4) for v in county.total_bounds]}")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
