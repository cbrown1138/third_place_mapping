"""Check the Phase 2 outputs and write docs/validation.md.

Hard checks (the script exits with an error if any fail):
  - 1,115 tracts, unique GEOIDs, identical to the TPI 1.1 Harris County list
  - every place has exactly one tract and one CTA, and its CTA is its tract's CTA
  - category counts add up to total_places for every tract and CTA
  - CTA totals equal the sum of their tracts
  - the TPI percentile formula reproduces the published TPI 1.1 scores

Comparisons with TPI 1.1 (reported, not failed): totals by place type,
correlation of tract counts, and the tracts with the largest changes.
"""

import sys

import geopandas as gpd
import numpy as np
import pandas as pd

from common import BOUNDARIES, PROCESSED, PROJECTED_CRS, ROOT, TAXONOMY, TPI_CATEGORIES, read_tpi, tpi_percentile

OUT = ROOT / "docs" / "validation.md"


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main() -> None:
    places = pd.read_csv(PROCESSED / "places.csv", dtype={"geoid": str})
    t = pd.read_csv(PROCESSED / "tract_scores.csv", dtype={"geoid": str})
    c = pd.read_csv(PROCESSED / "cta_scores.csv")
    taxonomy = pd.read_csv(TAXONOMY)
    tpi = read_tpi()
    harris = tpi[tpi["geoid"].str.startswith("48201")].set_index("geoid")
    reference = tpi[tpi["state_fips"] != "09"]
    tracts = gpd.read_file(BOUNDARIES, layer="tracts").to_crs(PROJECTED_CRS)
    ctas = gpd.read_file(BOUNDARIES, layer="ctas").to_crs(PROJECTED_CRS)
    county = gpd.read_file(BOUNDARIES, layer="county").to_crs(PROJECTED_CRS)

    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    # Tracts
    check("1,115 tracts with unique GEOIDs", len(t) == 1115 and t["geoid"].is_unique, f"{len(t)} rows")
    check("Tract list matches TPI 1.1", set(t["geoid"]) == set(harris.index))

    # Places
    tract_cta = t.set_index("geoid")["cta_code"]
    check("Every place has a tract and a CTA",
          places["geoid"].notna().all() and places["cta_code"].notna().all())
    check("Every place's tract is a Harris County tract", places["geoid"].isin(t["geoid"]).all())
    check("Every place's CTA is its tract's CTA",
          (places["geoid"].map(tract_cta) == places["cta_code"]).all())
    check("Place IDs are unique", places["place_id"].is_unique, f"{len(places):,} places")

    # Counts add up
    cat_cols = [f"{x}_count" for x in TPI_CATEGORIES]
    type_cols = [f"{x}_count" for x in taxonomy.loc[taxonomy["tpi_core"], "tpi_type"]]
    for name, df in (("tract", t), ("CTA", c)):
        check(f"Category counts sum to total_places for every {name}",
              (df[cat_cols].sum(axis=1) == df["total_places"]).all())
        check(f"Type counts sum to total_places for every {name}",
              (df[type_cols].sum(axis=1) == df["total_places"]).all())
    check("total_places equals core places in places.csv",
          t["total_places"].sum() == c["total_places"].sum() == int(places["in_core"].sum()),
          f"{int(places['in_core'].sum()):,}")
    roll = t.groupby("cta_code")[["total_places", "total_population", "pop_under_18"]].sum()
    cc = c.set_index("cta_code")
    check("CTA totals equal the sum of their tracts",
          (roll == cc[roll.columns]).all().all())

    # TPI formula
    repro = pd.Series(index=harris.index, dtype=float)
    for cls, ref in reference.groupby("urban_rural_class"):
        m = harris["urban_rural_class"] == cls
        repro[m] = tpi_percentile(harris.loc[m, "total_places"], ref["total_places"])
    diff = (repro - harris["third_place_percentile"]).abs()
    check("TPI formula reproduces published TPI 1.1 scores (within 1e-6)",
          diff.max() < 1e-6, f"max difference {diff.max():.2e}")

    # Geometry coverage (informational)
    county_area = county.area.iloc[0]
    cta_union = ctas.union_all()
    gap = county.geometry.iloc[0].difference(cta_union).area / county_area
    overlap = (ctas.area.sum() - cta_union.area) / county_area

    failed = [x for x in checks if not x[1]]

    # Comparison with TPI
    types = taxonomy.loc[taxonomy["tpi_core"], ["tpi_category", "tpi_type"]].copy()
    core = places[places["in_core"]]
    allp = places[places["tpi_core"]]
    types["tpi_1_1"] = [int(harris[f"{x}_count"].sum()) for x in types["tpi_type"]]
    types["this_project_named"] = [int((core["tpi_type"] == x).sum()) for x in types["tpi_type"]]
    types["this_project_all"] = [int((allp["tpi_type"] == x).sum()) for x in types["tpi_type"]]
    types["change_named"] = types["this_project_named"] - types["tpi_1_1"]
    types = types.sort_values("tpi_1_1", ascending=False)

    pearson = np.corrcoef(t["total_places"], t["tpi_total_places"])[0, 1]
    spearman = t["total_places"].rank().corr(t["tpi_total_places"].rank())
    pct_corr = t["local_percentile"].rank().corr(t["tpi_percentile"].rank())
    same = int((t["change_vs_tpi"] == 0).sum())
    within2 = int((t["change_vs_tpi"].abs() <= 2).sum())
    top = t.reindex(t["change_vs_tpi"].abs().sort_values(ascending=False).index).head(20)
    top = top[["geoid", "cta_name", "tpi_total_places", "total_places", "change_vs_tpi",
               "places_unnamed"]].rename(columns={"tpi_total_places": "tpi_1_1",
                                                    "total_places": "this_project"})
    cta_top = c.reindex(c["change_vs_tpi"].abs().sort_values(ascending=False).index).head(10)
    cta_top = cta_top[["cta_code", "cta_name", "tpi_total_places", "total_places", "change_vs_tpi"]]
    cta_top = cta_top.rename(columns={"tpi_total_places": "tpi_1_1", "total_places": "this_project"})

    n_all, n_named = len(places), int(places["has_name"].sum())
    pull = places["osm_pull"].iloc[0]
    lines = [
        "# Validation",
        "",
        f"Generated by `scripts/validate.py` from the OSM pull of {pull}. Re-run it after any change to the pipeline.",
        "",
        "## Checks",
        "",
        md_table(pd.DataFrame(
            [(n, "pass" if ok else "**FAIL**", d) for n, ok, d in checks],
            columns=["Check", "Result", "Detail"])),
        "",
        f"CTA coverage of the county: gaps {gap:.4%} of county area, overlaps {overlap:.4%}. "
        "Tracts are assigned to CTAs by overlap (`data/reference/tract_to_cta.csv`), so these "
        "slivers don't affect any count.",
        "",
        "## Which places count",
        "",
        f"- {n_all:,} places in Harris County after clipping and de-duplication; {n_named:,} have a name.",
        f"- The score counts **named** places with a TPI 1.1 tag: {int(places['in_core'].sum()):,}.",
        "- Why named only: the TPI's Harris County counts are close to this project's named counts "
        "and far below the all-places counts, especially for parks, gardens and sports centres, "
        "which are often mapped as unnamed areas. See the table below.",
        "- The extended tag set (gym, plaza, community garden, game cafe, hackerspace, workshop) has no "
        "Harris County places in this pull, so the extended total equals the core total.",
        "",
        "## Comparison with TPI 1.1 (OSM pulled November 2024)",
        "",
        f"- Total places: TPI 1.1 {int(t['tpi_total_places'].sum()):,}; this project "
        f"{int(t['total_places'].sum()):,} ({int(t['total_places'].sum() - t['tpi_total_places'].sum()):+,}).",
        f"- Tract counts: Pearson r = {pearson:.3f}, Spearman ρ = {spearman:.3f}. "
        f"{same} tracts have the same count, {within2} are within ±2.",
        f"- Local percentile vs. published TPI percentile (rank correlation): {pct_corr:.3f}.",
        "",
        "### By place type",
        "",
        md_table(types),
        "",
        "### Tracts with the largest changes",
        "",
        "Spot-check these in OSM: a large increase usually means new mapping since November 2024, "
        "not a pipeline difference.",
        "",
        md_table(top),
        "",
        "### CTAs with the largest changes",
        "",
        md_table(cta_top),
        "",
        "### Spot checks",
        "",
        "Checked by hand against the OSM API (`/api/0.6/nodes.json`, `/ways.json`):",
        "",
        "- **48201250500 (Atascocita), +39, Nov 28, 2026:** 48 of its 51 places were last edited "
        "after the TPI's pull of Nov 1–5, 2024, and 30 of the 31 that have never been edited since "
        "creation were created after it. The increase is new mapping, not a pipeline difference.",
        "",
    ]
    OUT.write_text("\n".join(lines))
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"Pearson {pearson:.3f}  Spearman {spearman:.3f}  same {same}  within±2 {within2}")
    print(f"Wrote {OUT.relative_to(ROOT)}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
