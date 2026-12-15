"""Historical district yield baseline. Never use derived nutrient or weather columns."""

from functools import lru_cache
from statistics import median
from unicodedata import normalize

import pandas as pd

from backend.datasets import RAW


def key(value):
    return "".join(c for c in normalize("NFKD", value.casefold()) if c.isalnum())


@lru_cache(maxsize=1)
def history():
    columns = ["State Name", "Dist Name", "Crop", "Year", "Yield_kg_per_ha"]
    rows = pd.read_csv(
        RAW / "Custom_Crops_yield_Historical_Dataset.csv", usecols=columns
    )
    groups = {}
    for state, district, crop, year, rate in rows[columns].itertuples(
        index=False, name=None
    ):
        if rate > 0:
            groups.setdefault((key(state), key(district), key(crop)), {})[year] = rate
    return groups


def suggest(state, district, crop, sowing):
    state, district = key(state), key(district)
    if state == "odisha":
        state = "orissa"
    if state == "maharashtra" and district == "nashik":
        district = "nasik"
    try:
        rates = history().get((state, district, key(crop)), {})
    except FileNotFoundError:
        return None
    end = min(int(sowing[:4]) - 1, 2017)
    years = [y for y in range(end - 4, end + 1) if y in rates]
    if len(years) < 4:
        return None
    return dict(
        kg_per_ha=round(median(rates[y] for y in years), 2),
        years=years,
    )
