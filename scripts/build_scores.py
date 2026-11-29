"""Count third places and score every tract and CTA.

Counts use the core (TPI-compatible) set: named places with a TPI 1.1 tag.
`places_extended` (named, any taxonomy tag) and `places_all` (named or not)
are kept for comparison.

Scores, all on a 0-1 scale:
  local_percentile     TPI formula, (units with fewer places) / (units - 1),
                       ranked among Harris County tracts, or among the 143 CTAs
  per_1k_percentile    the same formula applied to places per 1,000 residents
                       (blank for units with fewer than MIN_POP residents)
  national_percentile  tracts only: this project's count ranked against the
                       TPI 1.1 national reference distribution (tracts outside
                       Connecticut) in the tract's urban/rural class, as the
                       TPI does
  tpi_percentile       tracts only: the published TPI 1.1 score
  desert               local_percentile < 0.25 (the TPI's "limited availability")

CTA demographics are sums of their tracts (tracts nest in CTAs). The CTA median
income is an estimate: the population-weighted mean of tract medians.

Input:  data/processed/places.csv, data/interim/boundaries.gpkg,
        data/interim/acs_2022_tracts.csv, TPI 1.1
Output: data/processed/tract_scores.csv, data/processed/cta_scores.csv
"""

import geopandas as gpd
import pandas as pd

from common import BOUNDARIES, INTERIM, PROCESSED, TAXONOMY, TPI_CATEGORIES, read_tpi, tpi_percentile

DESERT = 0.25
MIN_POP = 500  # per-resident rates are left blank below this population


def count_places(places: pd.DataFrame, key: str, taxonomy: pd.DataFrame) -> pd.DataFrame:
    core = places[places["in_core"]]
    out = pd.DataFrame(index=pd.Index(sorted(places[key].unique()), name=key))
    out["total_places"] = core.groupby(key).size()
    out["places_extended"] = places[places["in_extended"]].groupby(key).size()
    out["places_all"] = places.groupby(key).size()
    out["places_unnamed"] = places[~places["has_name"]].groupby(key).size()
    for cat in TPI_CATEGORIES:
        out[f"{cat}_count"] = core[core["tpi_category"] == cat].groupby(key).size()
    for t in taxonomy.loc[taxonomy["tpi_core"], "tpi_type"]:
        out[f"{t}_count"] = core[core["tpi_type"] == t].groupby(key).size()
    return out


def add_rates(df: pd.DataFrame) -> pd.DataFrame:
    pop = df["total_population"].astype("Float64")
    df["low_population"] = pop < MIN_POP
    df["places_per_1k"] = (df["total_places"] / pop * 1000).where(pop >= MIN_POP).round(3)
    df["places_per_sqmi"] = (df["total_places"] / df["land_sqmi"]).where(df["land_sqmi"] > 0).round(3)
    df["local_percentile"] = tpi_percentile(df["total_places"]).round(6)
    df["per_1k_percentile"] = tpi_percentile(df["places_per_1k"].astype(float)).round(6)
    df["desert"] = df["local_percentile"] < DESERT
    return df


def main() -> None:
    taxonomy = pd.read_csv(TAXONOMY)
    places = pd.read_csv(PROCESSED / "places.csv", dtype={"geoid": str})
    acs = pd.read_csv(INTERIM / "acs_2022_tracts.csv", dtype={"geoid": str}).set_index("geoid")
    tracts = gpd.read_file(BOUNDARIES, layer="tracts", ignore_geometry=True).set_index("geoid")
    ctas = gpd.read_file(BOUNDARIES, layer="ctas", ignore_geometry=True).set_index("cta_code")

    tpi = read_tpi()
    reference = tpi[tpi["state_fips"] != "09"]
    harris_tpi = tpi[tpi["geoid"].str.startswith("48201")].set_index("geoid")

    # ---- Tracts ----
    t = tracts[["cta_code", "aland", "land_sqmi"]].join(ctas["cta_name"], on="cta_code")
    t["urban_rural_class"] = harris_tpi["urban_rural_class"]
    t = t.join(acs)
    counts = count_places(places, "geoid", taxonomy)
    t = t.join(counts)
    count_cols = list(counts.columns)
    t[count_cols] = t[count_cols].fillna(0).astype(int)
    t = add_rates(t)

    t["national_percentile"] = pd.NA
    for cls, ref in reference.groupby("urban_rural_class"):
        mask = t["urban_rural_class"] == cls
        t.loc[mask, "national_percentile"] = tpi_percentile(
            t.loc[mask, "total_places"], ref["total_places"]
        ).round(6)
    t["tpi_percentile"] = harris_tpi["third_place_percentile"]
    t["tpi_total_places"] = harris_tpi["total_places"]
    t["change_vs_tpi"] = t["total_places"] - t["tpi_total_places"]
    t = t.reset_index().sort_values("geoid")

    # ---- CTAs ----
    sums = ["aland", "land_sqmi", "total_population", "pop_25_plus", "bachelors_plus",
            "pop_under_18", "tpi_total_places"]
    c = ctas[["cta_name", "n_tracts"]].join(t.groupby("cta_code")[sums].sum())
    w = t.dropna(subset=["median_income"]).assign(
        wt=lambda d: d["total_population"] * d["median_income"]
    )
    by = w.groupby("cta_code")
    c["median_income_est"] = (by["wt"].sum() / by["total_population"].sum()).round(0).astype("Int64")
    c["pct_bachelors"] = (c["bachelors_plus"] / c["pop_25_plus"] * 100).round(2)
    c["pct_under_18"] = (c["pop_under_18"] / c["total_population"] * 100).round(2)
    counts = count_places(places, "cta_code", taxonomy)
    c = c.join(counts)
    count_cols = list(counts.columns)
    c[count_cols] = c[count_cols].fillna(0).astype(int)
    c = add_rates(c)
    c["change_vs_tpi"] = c["total_places"] - c["tpi_total_places"]
    c["profile_url"] = "https://www.datahouston.org/neighborhood/" + c.index + ".html"
    c = c.reset_index().sort_values("cta_code")

    PROCESSED.mkdir(parents=True, exist_ok=True)
    t.to_csv(PROCESSED / "tract_scores.csv", index=False)
    c.to_csv(PROCESSED / "cta_scores.csv", index=False)

    print(f"tracts: {len(t)}  places (core): {t['total_places'].sum():,}  "
          f"TPI 1.1: {int(t['tpi_total_places'].sum()):,}  deserts: {int(t['desert'].sum())}")
    print(f"CTAs:   {len(c)}  places (core): {c['total_places'].sum():,}  deserts: {int(c['desert'].sum())}")
    print("Wrote data/processed/tract_scores.csv, data/processed/cta_scores.csv")


if __name__ == "__main__":
    main()
