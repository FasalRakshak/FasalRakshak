import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

from ml.audit import audit

seed = 42
artifact = Path("ml/models/crop.joblib")


def metrics(m, x, y):
    pred = m.predict(x)
    p, r, f, _ = precision_recall_fscore_support(
        y, pred, average="macro", zero_division=0
    )
    return dict(accuracy=accuracy_score(y, pred), precision=p, recall=r, f1=f)


def run(evaluate=False):
    d = pd.read_csv("data/raw/Crop_recommendation.csv")
    assert list(d) == [
        "N",
        "P",
        "K",
        "temperature",
        "humidity",
        "ph",
        "rainfall",
        "label",
    ]
    assert (
        not d.isna().any().any() and not d.duplicated().any() and d.shape == (2200, 8)
    )
    y = d.pop("label")
    assert y.nunique() == 22 and y.value_counts().min() == 100
    assert (
        d.ph.between(0, 14).all()
        and d.humidity.between(0, 100).all()
        and (d[["N", "P", "K", "rainfall"]] >= 0).all().all()
    )
    x, t, a, b = train_test_split(d, y, test_size=0.2, random_state=seed, stratify=y)
    if evaluate:
        print(metrics(joblib.load(artifact), t, b))
        return
    audit()
    models = {
        "Decision tree": DecisionTreeClassifier(random_state=seed),
        "Random forest": RandomForestClassifier(n_estimators=200, random_state=seed),
        "Logistic regression": LogisticRegression(max_iter=1500),
        "Gradient boosting": HistGradientBoostingClassifier(
            max_iter=45, random_state=seed
        ),
    }
    cv = StratifiedKFold(5, shuffle=True, random_state=seed)
    table = {}
    for name, est in models.items():
        pipeline = make_pipeline(StandardScaler(), est)
        scores = cross_val_score(pipeline, x, a, cv=cv, scoring="f1_macro")
        table[name] = dict(cv=scores.mean(), sd=scores.std())
    winner = max(table, key=lambda k: table[k]["cv"])
    for name, est in models.items():
        m = make_pipeline(StandardScaler(), est).fit(x, a)
        table[name].update(metrics(m, t, b))
        if name == winner:
            artifact.parent.mkdir(exist_ok=True, parents=True)
            joblib.dump(m, artifact, compress=3)
            matrix = confusion_matrix(b, m.predict(t), labels=m.classes_).tolist()
            importance = dict(zip(d.columns, getattr(est, "feature_importances_", [])))
    report = dict(
        table=table,
        winner=winner,
        matrix=matrix,
        labels=m.classes_.tolist(),
        importance=importance,
        ranges={k: [float(x[k].min()), float(x[k].max())] for k in x},
        medians=x.groupby(a).median().round(2).to_dict("index"),
    )
    Path("reports/model.json").write_text(json.dumps(report, indent=2))
    print(winner, table)


if __name__ == "__main__":
    with threadpool_limits(2):
        run("--evaluate" in sys.argv)
