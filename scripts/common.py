"""Shared paths and helpers for the pipeline scripts."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
REFERENCE = ROOT / "data" / "reference"

BOUNDARIES = INTERIM / "boundaries.gpkg"
TAXONOMY = REFERENCE / "osm_tag_taxonomy.csv"
TPI_CSV = RAW / "tpi" / "third_place_index_1.1.csv"

PROJECTED_CRS = "EPSG:2278"  # NAD83 / Texas South Central, US feet
FEET_PER_METER = 3.280833333

TPI_CATEGORIES = [
    "food_beverage", "personal_service", "traditional_retail", "civic_educational",
    "public_spaces", "cultural_arts", "commercial_retail", "fitness_wellness",
    "work_creation", "entertainment_gaming",
]


def read_tpi(usecols: list[str] | None = None) -> pd.DataFrame:
    return pd.read_csv(
        TPI_CSV,
        dtype={"geoid": str, "geoid_2022": str, "state_fips": str},
        usecols=usecols,
    )


def tpi_percentile(values: pd.Series, reference: pd.Series | None = None) -> pd.Series:
    """TPI score: (reference units with fewer places) / (reference units - 1).

    Tied values get the same score. With no reference, units are ranked
    against each other.
    """
    ref = (values if reference is None else reference).dropna().sort_values().to_numpy()
    fewer = pd.Series(ref.searchsorted(values.to_numpy(), side="left"), index=values.index)
    return (fewer / (len(ref) - 1)).where(values.notna())
