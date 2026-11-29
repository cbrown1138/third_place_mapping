"""Export the web map's data files to web/public/data/.

  ctas.geojson    143 CTA polygons with scores, category counts and demographics
  tracts.geojson  1,115 tract polygons with the same, plus TPI 1.1 fields
  places.geojson  every Harris County place as a point (named and unnamed)
  county.geojson  Harris County outline
  meta.json       pull date, totals and file versions for the About panel

Polygons are simplified as a coverage (shapely.coverage_simplify), so
neighboring tracts and CTAs keep shared edges with no gaps or overlaps.
Coordinates are rounded to 5 decimals for polygons (about 1 m) and 6 for points.
"""

import json

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from common import BOUNDARIES, PROCESSED, PROJECTED_CRS, ROOT, TPI_CATEGORIES

OUT = ROOT / "web" / "public" / "data"
SIMPLIFY_FT = 60  # coverage simplification tolerance, in feet

DEMOGRAPHICS = ["total_population", "pct_bachelors", "pct_under_18", "land_sqmi"]
SCORES = ["total_places", "places_extended", "places_unnamed", "places_per_1k", "places_per_sqmi",
          "local_percentile", "per_1k_percentile", "desert", "low_population", "tpi_total_places"]
CATEGORY_COUNTS = [f"{c}_count" for c in TPI_CATEGORIES]


def simplify_coverage(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    proj = gdf.to_crs(PROJECTED_CRS)
    geoms = shapely.coverage_simplify(proj.geometry.values, SIMPLIFY_FT)
    proj = proj.set_geometry(gpd.GeoSeries(geoms, crs=PROJECTED_CRS, index=proj.index))
    return proj.to_crs(4326)


def clean_value(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NA:
        return None
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return round(float(v), 4)
    return v


def write_geojson(gdf: gpd.GeoDataFrame, name: str, precision: int, id_field: str | None = None) -> int:
    geoms = shapely.set_precision(gdf.geometry.values, 10 ** -precision)
    features = []
    for geom, (_, row) in zip(geoms, gdf.drop(columns="geometry").iterrows()):
        props = {k: clean_value(v) for k, v in row.items()}
        feat = {"type": "Feature", "properties": props,
                "geometry": json.loads(shapely.to_geojson(geom, indent=None))}
        if id_field:
            feat["id"] = props[id_field]
        features.append(feat)
    text = json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"))
    path = OUT / name
    path.write_text(text)
    return len(text)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(PROCESSED / "tract_scores.csv", dtype={"geoid": str})
    c = pd.read_csv(PROCESSED / "cta_scores.csv")
    places = pd.read_csv(PROCESSED / "places.csv", dtype={"geoid": str})

    tracts = gpd.read_file(BOUNDARIES, layer="tracts")[["geoid", "geometry"]]
    ctas = gpd.read_file(BOUNDARIES, layer="ctas")[["cta_code", "geometry"]]
    county = gpd.read_file(BOUNDARIES, layer="county")

    # CTAs
    cta_cols = ["cta_code", "cta_name", "n_tracts", *DEMOGRAPHICS, "median_income_est",
                *SCORES, *CATEGORY_COUNTS, "profile_url"]
    cg = simplify_coverage(ctas).merge(c[cta_cols], on="cta_code", validate="1:1")
    cg = cg.rename(columns={"median_income_est": "median_income"})
    cg.insert(0, "id", cg["cta_code"])
    cta_bytes = write_geojson(cg, "ctas.geojson", 5, "id")

    # Tracts
    tract_cols = ["geoid", "cta_code", "cta_name", "urban_rural_class", *DEMOGRAPHICS,
                  "median_income", *SCORES, "tpi_percentile", *CATEGORY_COUNTS]
    tg = simplify_coverage(tracts).merge(t[tract_cols], on="geoid", validate="1:1")
    tg.insert(0, "id", tg["geoid"])
    tract_bytes = write_geojson(tg, "tracts.geojson", 5, "id")

    # Places
    p = places.copy()
    addr = (p["addr_housenumber"].fillna("").astype(str).str.replace(r"\.0$", "", regex=True)
            + " " + p["addr_street"].fillna("")).str.strip()
    pg = gpd.GeoDataFrame(
        {
            "id": p["place_id"],
            "name": p["name"],
            "category": p["tpi_category"],
            "type": p["tpi_type"],
            "named": p["has_name"],
            "address": addr.where(addr != ""),
            "geoid": p["geoid"],
            "cta_code": p["cta_code"],
        },
        geometry=gpd.points_from_xy(p["lon"], p["lat"]),
        crs=4326,
    )
    place_bytes = write_geojson(pg, "places.geojson", 6)

    # County outline
    co = simplify_coverage(county)[["geoid", "name", "geometry"]]
    write_geojson(co, "county.geojson", 5)

    meta = {
        "osm_pull": str(places["osm_pull"].iloc[0]),
        "places_total": int(len(places)),
        "places_named": int(places["has_name"].sum()),
        "places_scored": int(places["in_core"].sum()),
        "tpi_places": int(t["tpi_total_places"].sum()),
        "tracts": int(len(t)),
        "ctas": int(len(c)),
        "population": int(t["total_population"].sum()),
        "tract_deserts": int(t["desert"].sum()),
        "cta_per_1k_deserts": int((c["per_1k_percentile"] < 0.25).sum()),
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))

    kb = lambda n: f"{n / 1024:,.0f} KB"  # noqa: E731
    print(f"ctas.geojson {kb(cta_bytes)}  tracts.geojson {kb(tract_bytes)}  "
          f"places.geojson {kb(place_bytes)}")
    print(f"Wrote {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
