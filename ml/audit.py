import hashlib
import json
from pathlib import Path

import pandas as pd


def audit():
    inventory = {}
    for path in sorted(Path("data/raw").glob("*.csv")):
        d = pd.read_csv(path)
        fields = {}
        for k, x in d.items():
            fields[k] = dict(
                dtype=str(x.dtype),
                missing=int(x.isna().sum()),
                unique=x.nunique(),
                range=[float(x.min()), float(x.max())]
                if pd.api.types.is_numeric_dtype(x)
                else None,
            )
        extra = {}
        if "Crop" in d:
            for crop, g in d.groupby("Crop"):
                extra[crop] = {
                    k: (g[k + "_req_kg_per_ha"] / g.Yield_kg_per_ha)
                    .round(7)
                    .unique()
                    .tolist()[:5]
                    for k in "NPK"
                }
                extra[crop]["distinct_climate_rows"] = len(
                    g.iloc[:, 14:].drop_duplicates()
                )
        if "label" in d:
            extra = d.label.value_counts().to_dict()
        inventory[path.name] = dict(
            rows=len(d),
            columns=len(fields),
            missing=int(d.isna().sum().sum()),
            duplicates=int(d.duplicated().sum()),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            fields=fields,
            checks=extra,
        )
    Path("reports").mkdir(exist_ok=True)
    Path("reports/inventory.json").write_text(json.dumps(inventory, indent=2))


if __name__ == "__main__":
    audit()
