import numpy as np
import pandas as pd
import joblib
from pathlib import Path

from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
from sklearn.metrics import classification_report, confusion_matrix

out = Path("outputs_multiscale")

df = pd.read_csv("QUAKEWISE_image_splits_1000.csv")

train = df[df["split"] == "train"]
val = df[df["split"] == "validation"]

X = np.concatenate([
    np.load(out / "resnet18_train.npy"),
    np.load(out / "efficientnet_b0_train.npy")
], axis=1)

X_val = np.concatenate([
    np.load(out / "resnet18_val.npy"),
    np.load(out / "efficientnet_b0_val.npy")
], axis=1)

y = train["class_id"].to_numpy()
y_val = val["class_id"].to_numpy()
groups = train["building_id"].to_numpy()

assert len(X) == len(y) == 750
assert len(X_val) == len(y_val) == 75

models = {}

for stage in [3, 2, 1]:

    mask = y <= stage
    target = (y[mask] == stage).astype(int)

    pipeline = make_pipeline(
        StandardScaler(),
        SVC(class_weight="balanced")
    )

    cv = StratifiedGroupKFold(
        n_splits=5,
        shuffle=True,
        random_state=42
    )

    search = GridSearchCV(
        pipeline,
        [
            {
                "svc__kernel": ["linear"],
                "svc__C": [0.001, 0.01, 0.1]
            },
            {
                "svc__kernel": ["rbf"],
                "svc__C": [0.1, 1, 10]
            }
        ],
        scoring="f1_macro",
        cv=cv,
        n_jobs=1
    )

    print("Training stage:", stage, flush=True)

    search.fit(
        X[mask],
        target,
        groups=groups[mask]
    )

    models[stage] = search.best_estimator_

    print("Best CV F1:", search.best_score_)
    print("Parameters:", search.best_params_)

pred = np.zeros(len(X_val), dtype=int)
remaining = np.ones(len(X_val), dtype=bool)

for stage in [3, 2, 1]:

    indices = np.flatnonzero(remaining)

    if len(indices) == 0:
        break

    decisions = models[stage].predict(
        X_val[indices]
    )

    selected = indices[decisions == 1]

    pred[selected] = stage
    remaining[selected] = False

classes = [
    "no_visible_damage",
    "minor",
    "moderate",
    "severe_or_collapse"
]

report = classification_report(
    y_val,
    pred,
    labels=[0, 1, 2, 3],
    target_names=classes,
    digits=4,
    zero_division=0
)

print("\nHIERARCHICAL RESULTS:")
print(report)

print("\nCONFUSION MATRIX:")
print(confusion_matrix(
    y_val, pred, labels=[0, 1, 2, 3]
))

joblib.dump(
    models,
    out / "hierarchical_svm.joblib"
)

(out / "hierarchical_report.txt").write_text(report)

print("\nHIERARCHICAL TRAINING COMPLETE!")
