"""Build the 2020 tract-to-CTA crosswalk for Harris County.

Kinder CTAs are aggregations of whole 2020 Census tracts, so each tract should
fall almost entirely inside one CTA. This script assigns each Harris County
tract to the CTA it overlaps most, records the overlap share, and checks the
result against the TPI 1.1 tract list.

Inputs (data/raw/):
  tiger/tl_2020_48_tract/tl_2020_48_tract.shp
  kinder/cta2020_boundaries.geojson
  tpi/third_place_index_1.1.csv
Output:
  data/reference/tract_to_cta.csv
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "reference" / "tract_to_cta.csv"

CRS = "EPSG:2278"  # NAD83 / Texas South Central (US ft)
HARRIS = "201"
MIN_SHARE = 0.95  # flag tracts with less than this share inside their CTA


def main() -> None:
    tracts = gpd.read_file(RAW / "tiger" / "tl_2020_48_tract" / "tl_2020_48_tract.shp")
    tracts = tracts[tracts["COUNTYFP"] == HARRIS][["GEOID", "ALAND", "AWATER", "geometry"]]
    tracts = tracts.to_crs(CRS)
    tracts["tract_area"] = tracts.geometry.area

    ctas = gpd.read_file(RAW / "kinder" / "cta2020_boundaries.geojson")
    ctas = ctas[["cta_code", "cta_name", "geometry"]].to_crs(CRS)

    pieces = gpd.overlay(tracts, ctas, how="intersection", keep_geom_type=True)
    pieces["share"] = pieces.geometry.area / pieces["tract_area"]
    best = (
        pieces.sort_values("share", ascending=False)
        .drop_duplicates("GEOID")
        .set_index("GEOID")
    )

    xwalk = tracts[["GEOID", "ALAND", "AWATER"]].set_index("GEOID").join(
        best[["cta_code", "cta_name", "share"]]
    )
    xwalk = xwalk.reset_index().rename(columns={"GEOID": "geoid", "share": "overlap_share"})
    xwalk["overlap_share"] = xwalk["overlap_share"].round(4)
    xwalk = xwalk.sort_values("geoid")

    # Checks
    tpi = pd.read_csv(
        RAW / "tpi" / "third_place_index_1.1.csv",
        dtype={"geoid": str, "geoid_2022": str, "state_fips": str},
        usecols=["geoid"],
    )
    tpi_harris = set(tpi.loc[tpi["geoid"].str.startswith("48201"), "geoid"])
    tiger_harris = set(xwalk["geoid"])

    unassigned = xwalk[xwalk["cta_code"].isna()]
    weak = xwalk[xwalk["overlap_share"] < MIN_SHARE]
    empty_ctas = sorted(set(ctas["cta_code"]) - set(xwalk["cta_code"].dropna()))
    tracts_per_cta = xwalk.groupby("cta_code").size()

    print(f"Harris tracts (TIGER 2020): {len(tiger_harris)}")
    print(f"Harris tracts (TPI 1.1):    {len(tpi_harris)}")
    print(f"  in TIGER not TPI: {sorted(tiger_harris - tpi_harris)}")
    print(f"  in TPI not TIGER: {sorted(tpi_harris - tiger_harris)}")
    print(f"CTAs: {len(ctas)}; CTAs with no tract: {empty_ctas}")
    print(
        f"Tracts per CTA: min {tracts_per_cta.min()}, "
        f"median {tracts_per_cta.median():.0f}, max {tracts_per_cta.max()}"
    )
    print(f"Unassigned tracts: {len(unassigned)}")
    print(f"Tracts with overlap share < {MIN_SHARE}: {len(weak)}")
    if len(weak):
        print(weak.to_string(index=False))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    xwalk.to_csv(OUT, index=False)
    print(f"Wrote {OUT.relative_to(ROOT)} ({len(xwalk)} rows)")


if __name__ == "__main__":
    main()
