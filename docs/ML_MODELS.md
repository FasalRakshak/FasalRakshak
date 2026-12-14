# Model card

Crop recommendation is supervised multiclass classification. Each row contains N, P, K, temperature, humidity, ph and rainfall, with label as target. Use .\train_models.bat from the project root and .\.venv\Scripts\python.exe -m ml.train --evaluate for an independent saved-model score. See reports/model.json for class order, confusion counts, per-feature ranges, training medians and importance.

Validate shape, schema, missing values, duplicates, class counts and ranges before splitting. Seed 42, stratified 80/20 split, 1,760 development rows, 440 untouched test rows. Five shuffled stratified folds inside development. Fit StandardScaler inside each pipeline and fold. This helps logistic regression and preserves feature ordering for trees. Select on mean validation macro F1 before computing any test metrics. Refit each on development only.

| Algorithm | CV F1 ± SD | Test accuracy | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Decision tree | .98522 ± .00679 | .97955 | .98060 | .97955 | .97942 |
| Random forest | .99372 ± .00457 | .99545 | .99567 | .99545 | .99545 |
| Logistic regression | .96782 ± .00677 | .97273 | .97402 | .97273 | .97246 |
| Histogram gradient boosting | .99262 ± .00385 | .98864 | .98957 | .98864 | .98861 |

The 200-tree Random Forest won by a small validation margin. The difference from boosting is smaller than fold variation. No claim of significant superiority. It classified 438 of 440 test examples correctly. The classifier and scaler are stored together at ml/models/crop.joblib and cached in memory. Only positive support candidates appear, up to three. Per-crop training medians provide context. Impurity importance is global and can favor high-cardinality features.

The benchmark has no field grouping, year or season. Random splits cannot show generalization across regions. Scores are uncalibrated and cannot estimate harvest success. Reject inputs outside training ranges. No automatic mapping from daily forecast to benchmark rain.

No yield regressor was fitted. DATASETS.md documents reverse-derived nutrients and constant climate. MAE, RMSE and R² are inapplicable to the scenario calculator.
