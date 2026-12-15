# Data audit

The four original Kaggle files in data/raw are included in Git and Render. See [dataset credits and reuse restrictions](../DATASET_LICENSES.md). The Docker build verifies the files against the existing inventory before deployment. Run .venv/Scripts/python -m ml.audit for reports/inventory.json with SHA-256, types, ranges, null counts, cardinalities and checks by column. No joins, imputation or raw edits.

| File | Rows × columns | Null cells | Exact duplicates | Interpretation |
|---|---:|---:|---:|---|
| Crop_recommendation.csv | 2200 × 8 | 0 | 0 | Seven numeric features and 22 balanced labels. N/P/K scale unclear. Assume °C, relative humidity %, pH and mm, rainfall period unknown. No season, region, farm or year. Physical ranges plausible. Only PLAN uses this file. |
| Custom_Crops_yield_Historical_Dataset.csv | 50765 × 20 | 0 | 0 | 1966–2017, 20 states, 311 distinct district names, rice, cotton, chickpea and maize. Codes are identifiers. Area ha, target kg/ha per header. Extreme 0.28 to 58363.64 needs verification. |
| district wise rainfall normal.csv | 641 × 19 | 0 | 0 | 35 state/UT labels, 637 district names. The Kaggle card identifies 1951-2000 as the normal period. District alone is ambiguous. |
| rainfall in india 1901-2015.csv | 4116 × 19 | 134 | 0 | 36 subdivision labels, incomplete year coverage. Keep missing months distinct from zero. |

Both rainfall tables contain nonnegative monthly, seasonal and annual amounts (assumed mm). Totals overlap components and would leak targets. Display historical annual observations by explicit subdivision only, never infer a district match. Separate crop-wise files from report table 5.1 absent.

Yield audit found exactly one environmental vector per crop (temperature, humidity, pH, rain, wind, solar). Nutrient requirements are multiples of yield, e.g. rice N = 0.025 × yield, and totals encode area too. Exclude the file from predictive use pending verification. A future district baseline should hold out later years and verify actual pre-sowing area availability.
