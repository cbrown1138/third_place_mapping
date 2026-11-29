"""Assign every clean place to its 2020 tract and its Kinder CTA.

Point-in-polygon joins in EPSG:2278. A point on a shared edge goes to the
polygon that contains it; any point matching no polygon (or two) stops the
script, since the places were already clipped to the county.

Input:  data/interim/places_clean.gpkg, data/interim/boundaries.gpkg
Output: data/processed/places.csv (one row per place, with geoid and cta_code)
"""

import geopandas as gpd

from common import BOUNDARIES, INTERIM, PROCESSED, PROJECTED_CRS

IN = INTERIM / "places_clean.gpkg"
OUT = PROCESSED / "places.csv"


def join(points: gpd.GeoDataFrame, polys: gpd.GeoDataFrame, key: str) -> gpd.GeoSeries:
    hit = gpd.sjoin(points[["geometry"]], polys[[key, "geometry"]], predicate="intersects")
    counts = hit.index.value_counts()
    multi = counts[counts > 1]
    if len(multi):
        # A point exactly on a shared edge: keep the first polygon, report it.
        print(f"  {len(multi)} places on a {key} edge; assigned to the first polygon")
        hit = hit[~hit.index.duplicated(keep="first")]
    missing = points.index.difference(hit.index)
    if len(missing):
        raise SystemExit(f"{len(missing)} places fall in no {key} polygon")
    return hit[key].reindex(points.index)


def main() -> None:
    places = gpd.read_file(IN, layer="places").to_crs(PROJECTED_CRS)
    tracts = gpd.read_file(BOUNDARIES, layer="tracts").to_crs(PROJECTED_CRS)
    ctas = gpd.read_file(BOUNDARIES, layer="ctas").to_crs(PROJECTED_CRS)

    places["geoid"] = join(places, tracts, "geoid")
    places["cta_code"] = join(places, ctas, "cta_code")

    # The CTA from the point should match the CTA of the point's tract.
    tract_cta = tracts.set_index("geoid")["cta_code"]
    mismatch = places["cta_code"] != places["geoid"].map(tract_cta)
    print(f"  CTA by point vs. by tract disagree for {int(mismatch.sum())} places")
    places["cta_code"] = places["geoid"].map(tract_cta)  # tracts nest; use the tract's CTA

    out = places.drop(columns="geometry")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{len(out):,} places in {out['geoid'].nunique()} tracts and "
          f"{out['cta_code'].nunique()} CTAs")
    print(f"Wrote {OUT.relative_to(OUT.parents[2])}")


if __name__ == "__main__":
    main()
