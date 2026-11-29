"""Check that the web map's data files match data/processed/.

Compares every CTA and tract in web/public/data/ with cta_scores.csv and
tract_scores.csv, field by field, and every place with places.csv. Exits with
an error on any mismatch. Run after export_web.py.
"""

import json
import math
import sys

import pandas as pd

from common import PROCESSED, ROOT

WEB = ROOT / "web" / "public" / "data"
TOL = 1e-3  # export rounds floats to 4 decimals


def same(a, b) -> bool:
    a_na = a is None or (isinstance(a, float) and math.isnan(a))
    b_na = b is None or (isinstance(b, float) and math.isnan(b)) or b is pd.NA
    if a_na or b_na:
        return a_na and b_na
    if isinstance(a, bool) or isinstance(b, (bool,)):
        return bool(a) == bool(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= TOL * max(1, abs(b))
    return str(a) == str(b)


def compare(name: str, features: list, table: pd.DataFrame, key: str, rename: dict) -> int:
    rows = table.set_index(key)
    bad = 0
    ids = {f["properties"][key] for f in features}
    if ids != set(rows.index):
        print(f"FAIL {name}: id sets differ ({len(ids)} on the map, {len(rows)} in the table)")
        bad += 1
    for f in features:
        p = f["properties"]
        row = rows.loc[p[key]]
        for field, value in p.items():
            col = rename.get(field, field)
            if col in ("id", key) or col not in row.index:
                continue
            want = row[col]
            want = want.item() if hasattr(want, "item") else want
            if not same(value, want):
                bad += 1
                if bad <= 10:
                    print(f"FAIL {name} {p[key]} {field}: map {value!r} vs table {want!r}")
    fields = len(features[0]["properties"])
    print(f"{'PASS' if not bad else 'FAIL'} {name}: {len(features)} features, {fields} fields each")
    return bad


def main() -> None:
    ctas = json.loads((WEB / "ctas.geojson").read_text())["features"]
    tracts = json.loads((WEB / "tracts.geojson").read_text())["features"]
    places = json.loads((WEB / "places.geojson").read_text())["features"]
    c = pd.read_csv(PROCESSED / "cta_scores.csv")
    t = pd.read_csv(PROCESSED / "tract_scores.csv", dtype={"geoid": str})
    p = pd.read_csv(PROCESSED / "places.csv", dtype={"geoid": str})

    bad = compare("ctas", ctas, c, "cta_code", {"median_income": "median_income_est"})
    bad += compare("tracts", tracts, t, "geoid", {})

    web_places = pd.DataFrame([f["properties"] for f in places]).set_index("id")
    p = p.set_index("place_id")
    checks = {
        "same place IDs": set(web_places.index) == set(p.index),
        "same names": (web_places["name"].fillna("") == p.loc[web_places.index, "name"].fillna("")).all(),
        "same categories": (web_places["category"] == p.loc[web_places.index, "tpi_category"]).all(),
        "same named flag": (web_places["named"] == p.loc[web_places.index, "has_name"]).all(),
        "same tract": (web_places["geoid"] == p.loc[web_places.index, "geoid"]).all(),
    }
    for k, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'} places: {k}")
        bad += 0 if ok else 1

    # Totals the map shows per area must match the places it draws.
    named = web_places[web_places["named"]]
    by_cta = named.groupby("cta_code").size()
    cta_totals = pd.Series({f["properties"]["cta_code"]: f["properties"]["total_places"] for f in ctas})
    ok = (by_cta.reindex(cta_totals.index, fill_value=0) == cta_totals).all()
    print(f"{'PASS' if ok else 'FAIL'} CTA totals equal the named points drawn in each CTA")
    bad += 0 if ok else 1

    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
