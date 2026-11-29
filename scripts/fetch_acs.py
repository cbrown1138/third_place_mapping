"""Download ACS 2022 5-year demographics for Harris County tracts.

Uses the Census Bureau's table-based summary files, which need no API key
(the Census API now requires one). Each table file covers every geography in
the U.S.; it is saved unchanged and filtered to Harris County tracts here.

Raw:     data/raw/acs/acsdt5y2022-<table>.dat  (pipe-delimited, unchanged)
Output:  data/interim/acs_2022_tracts.csv

Fields (the Third Place Index's demographics):
  total_population  B01003_E001
  median_income     B19013_E001 (household median; blank where suppressed)
  pct_bachelors     B15003_E022..E025 / B15003_E001 * 100 (bachelor's or higher, age 25+)
  pop_under_18      B09001_E001 (population under 18 in households)
  pct_under_18      pop_under_18 / total_population * 100
Counts behind each percentage (pop_25_plus, bachelors_plus) are kept so CTAs
can be rolled up by summing. Margins of error are kept for population and income.
"""

from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "acs"
OUT = ROOT / "data" / "interim" / "acs_2022_tracts.csv"

BASE = "https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData"
TABLES = ["b01003", "b19013", "b15003", "b09001"]
HARRIS_TRACT_PREFIX = "1400000US48201"
# Census codes for suppressed or unavailable estimates and margins.
SENTINELS = [-666666666, -999999999, -888888888, -222222222, -333333333, -555555555]


def download(table: str) -> Path:
    path = RAW_DIR / f"acsdt5y2022-{table}.dat"
    if path.exists():
        return path
    url = f"{BASE}/{path.name}"
    print(f"Downloading {url}")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=600) as resp:
        resp.raise_for_status()
        tmp = path.with_suffix(".part")
        with tmp.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
        tmp.rename(path)
    return path


def read_harris(table: str) -> pd.DataFrame:
    df = pd.read_csv(download(table), sep="|", dtype={"GEO_ID": str})
    df = df[df["GEO_ID"].str.startswith(HARRIS_TRACT_PREFIX)].copy()
    df["geoid"] = df.pop("GEO_ID").str.removeprefix("1400000US")
    cols = [c for c in df.columns if c != "geoid"]
    df[cols] = df[cols].apply(pd.to_numeric).replace(SENTINELS, pd.NA).astype("Int64")
    return df.set_index("geoid")


def main() -> None:
    t = {table: read_harris(table) for table in TABLES}
    pop, inc, edu, kids = t["b01003"], t["b19013"], t["b15003"], t["b09001"]

    out = pd.DataFrame(index=pop.index.sort_values())
    out["total_population"] = pop["B01003_E001"]
    out["total_population_moe"] = pop["B01003_M001"]
    out["median_income"] = inc["B19013_E001"]
    out["median_income_moe"] = inc["B19013_M001"]
    out["pop_25_plus"] = edu["B15003_E001"]
    out["bachelors_plus"] = edu[[f"B15003_E0{n}" for n in (22, 23, 24, 25)]].sum(axis=1)
    out["pct_bachelors"] = (out["bachelors_plus"] / out["pop_25_plus"] * 100).astype("Float64").round(2)
    out["pop_under_18"] = kids["B09001_E001"]
    out["pct_under_18"] = (out["pop_under_18"] / out["total_population"] * 100).astype("Float64")
    out = out.reset_index()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"tracts: {len(out)}  population: {out['total_population'].sum():,}")
    print(f"median income missing: {out['median_income'].isna().sum()}")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
