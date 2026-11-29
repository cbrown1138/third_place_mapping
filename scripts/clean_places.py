"""Turn raw Overpass responses into one clean row per third place.

Steps:
  1. Read every category file in data/raw/osm/<date>/ and keep one row per OSM
     element. An element tagged with more than one taxonomy tag (for example
     amenity=cafe and shop=coffee) gets the first match in taxonomy order as its
     primary type; all matches are listed in `matched_tags`.
  2. Clip to the TIGER 2020 Harris County outline.
  3. Remove duplicates: the same place mapped twice, as a point and as an
     outline, or as two points. Places of the same type with the same normalized
     name within DEDUPE_M meters are merged, keeping the relation, then way,
     then node, then the element with the most tags.
  4. Flag the places that count toward each score:
       has_name   the place has a name tag. The TPI's Harris County counts track
                  named places closely, so `in_core` requires a name.
       in_core    named, and the tag has its own TPI 1.1 column (TPI-compatible)
       in_extended named, any taxonomy tag

Output: data/interim/places_clean.gpkg (layer "places", EPSG:4326)
Usage:  python scripts/clean_places.py [--date YYYY-MM-DD]
"""

import argparse
import json
import re

import geopandas as gpd
import numpy as np
import pandas as pd

from common import BOUNDARIES, FEET_PER_METER, INTERIM, PROJECTED_CRS, RAW, TAXONOMY

OUT = INTERIM / "places_clean.gpkg"
DEDUPE_M = 25
TYPE_RANK = {"relation": 0, "way": 1, "node": 2}
KEEP_TAGS = ["name", "brand", "addr:housenumber", "addr:street", "addr:city", "addr:postcode",
             "website", "opening_hours", "access", "garden:type", "religion"]


def latest_pull() -> str:
    dates = sorted(p.name for p in (RAW / "osm").iterdir() if p.is_dir())
    if not dates:
        raise SystemExit("No OSM pulls in data/raw/osm/. Run fetch_osm_places.py first.")
    return dates[-1]


def read_raw(pull: str, taxonomy: pd.DataFrame) -> pd.DataFrame:
    folder = RAW / "osm" / pull
    lookup = list(taxonomy.itertuples(index=False))
    rows, seen = [], set()
    for path in sorted(folder.glob("*.json")):
        if path.name == "manifest.json":
            continue
        for el in json.loads(path.read_text())["elements"]:
            key = (el["type"], el["id"])
            if key in seen:
                continue
            seen.add(key)
            tags = el.get("tags", {})
            matches = [t for t in lookup if tags.get(t.tag_key) == t.tag_value]
            if not matches:
                continue
            lat = el.get("lat", el.get("center", {}).get("lat"))
            lon = el.get("lon", el.get("center", {}).get("lon"))
            primary = matches[0]
            row = {
                "osm_type": el["type"],
                "osm_id": el["id"],
                "tag_key": primary.tag_key,
                "tag_value": primary.tag_value,
                "tpi_category": primary.tpi_category,
                "tpi_type": primary.tpi_type,
                "tpi_core": bool(primary.tpi_core),
                "matched_tags": ";".join(f"{t.tag_key}={t.tag_value}" for t in matches),
                "n_tags": len(tags),
                "lat": lat,
                "lon": lon,
            }
            row.update({k.replace(":", "_"): tags.get(k) for k in KEEP_TAGS})
            rows.append(row)
    df = pd.DataFrame(rows)
    df["osm_url"] = "https://www.openstreetmap.org/" + df["osm_type"] + "/" + df["osm_id"].astype(str)
    return df


def normalize_name(name: pd.Series) -> pd.Series:
    return name.fillna("").str.lower().map(lambda s: re.sub(r"[^a-z0-9]", "", s))


def find_duplicates(places: gpd.GeoDataFrame) -> pd.Series:
    """Return a duplicate-group label for every place (its own index if unique)."""
    pts = places.to_crs(PROJECTED_CRS)[["geometry"]].copy()
    pts["tpi_type"] = places["tpi_type"]
    pts["norm_name"] = normalize_name(places["name"])
    named = pts[pts["norm_name"] != ""]
    buf = named.copy()
    buf["geometry"] = named.buffer(DEDUPE_M * FEET_PER_METER)
    pairs = gpd.sjoin(named, buf, predicate="within", how="inner")
    pairs = pairs[
        (pairs.index != pairs["index_right"])
        & (pairs["tpi_type_left"] == pairs["tpi_type_right"])
        & (pairs["norm_name_left"] == pairs["norm_name_right"])
    ]
    # Union-find over the matched pairs.
    parent = {i: i for i in places.index}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b in zip(pairs.index, pairs["index_right"]):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return pd.Series({i: find(i) for i in places.index})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=None, help="OSM pull folder (default: latest)")
    args = parser.parse_args()
    pull = args.date or latest_pull()

    taxonomy = pd.read_csv(TAXONOMY)
    raw = read_raw(pull, taxonomy)
    print(f"pull {pull}: {len(raw):,} elements with a taxonomy tag")
    no_coord = raw["lat"].isna().sum()
    raw = raw.dropna(subset=["lat", "lon"])

    places = gpd.GeoDataFrame(raw, geometry=gpd.points_from_xy(raw["lon"], raw["lat"]), crs=4326)
    county = gpd.read_file(BOUNDARIES, layer="county")
    inside = places.within(county.geometry.iloc[0])
    places = places[inside].reset_index(drop=True)
    print(f"  dropped {no_coord} without coordinates, {int((~inside).sum()):,} outside Harris County")

    places["dup_group"] = find_duplicates(places)
    places["type_rank"] = places["osm_type"].map(TYPE_RANK)
    places = places.sort_values(["dup_group", "type_rank", "n_tags"], ascending=[True, True, False])
    group_size = places.groupby("dup_group")["osm_id"].transform("size")
    places["n_merged"] = group_size
    before = len(places)
    places = places.drop_duplicates("dup_group", keep="first")
    print(f"  merged {before - len(places):,} duplicates (same type and name within {DEDUPE_M} m)")

    places["has_name"] = places["name"].notna() & (places["name"].str.strip() != "")
    places["access_private"] = places["access"].isin(["private", "no"])
    places["in_core"] = places["has_name"] & places["tpi_core"]
    places["in_extended"] = places["has_name"]
    places["multi_tag"] = places["matched_tags"].str.contains(";")
    places["place_id"] = places["osm_type"].str[0] + places["osm_id"].astype(str)
    places["osm_pull"] = pull

    cols = ["place_id", "osm_type", "osm_id", "osm_url", "name", "brand", "tpi_category",
            "tpi_type", "tag_key", "tag_value", "matched_tags", "multi_tag", "tpi_core",
            "has_name", "in_core", "in_extended", "access", "access_private", "garden_type",
            "religion", "addr_housenumber", "addr_street", "addr_city", "addr_postcode",
            "website", "opening_hours", "n_merged", "osm_pull", "lon", "lat", "geometry"]
    places = places[cols].sort_values(["tpi_category", "tpi_type", "place_id"]).reset_index(drop=True)
    assert places["place_id"].is_unique

    OUT.parent.mkdir(parents=True, exist_ok=True)
    places.to_file(OUT, layer="places", driver="GPKG")

    print(f"  {len(places):,} places in Harris County")
    print(f"    named: {int(places['has_name'].sum()):,}  "
          f"core (TPI-compatible): {int(places['in_core'].sum()):,}  "
          f"extended: {int(places['in_extended'].sum()):,}  "
          f"multi-tag: {int(places['multi_tag'].sum()):,}")
    print(f"Wrote {OUT.relative_to(OUT.parents[2])}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
