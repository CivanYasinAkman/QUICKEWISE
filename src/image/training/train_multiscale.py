import csv
import json
from pathlib import Path

import numpy as np
import torch
import joblib

from PIL import Image, ImageOps
from torch import nn
from torchvision import transforms
from torchvision.models import (
    resnet18, ResNet18_Weights,
    efficientnet_b0, EfficientNet_B0_Weights
)

from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC
from sklearn.model_selection import (
    StratifiedGroupKFold, GridSearchCV
)
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    recall_score,
    accuracy_score
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs_multiscale"
OUT.mkdir(exist_ok=True)

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

CLASSES = [
    "no_visible_damage",
    "minor",
    "moderate",
    "severe_or_collapse"
]

torch.manual_seed(42)
np.random.seed(42)

with (ROOT / "QUAKEWISE_image_splits_1000.csv").open(
    encoding="utf-8-sig"
) as f:
    rows = list(csv.DictReader(f))

train = [r for r in rows if r["split"] == "train"]
val = [r for r in rows if r["split"] == "validation"]

assert len(train) == 750
assert len(val) == 75

normalize = transforms.Normalize(
    mean=[0.485, 0.456, 0.406],
    std=[0.229, 0.224, 0.225]
)

to_tensor = transforms.Compose([
    transforms.ToTensor(),
    normalize
])


def prepare(image, size):
    image = ImageOps.pad(
        image,
        (size, size),
        method=Image.BILINEAR,
        color=(124, 116, 104)
    )
    return to_tensor(image)


def get_views(image):
    w, h = image.size

    boxes = [
        (0, 0, int(w * 0.65), int(h * 0.65)),
        (int(w * 0.35), 0, w, int(h * 0.65)),
        (0, int(h * 0.35), int(w * 0.65), h),
        (int(w * 0.35), int(h * 0.35), w, h)
    ]

    global_view = prepare(image, 384)

    local_views = torch.stack([
        prepare(image.crop(box), 224)
        for box in boxes
    ])

    return global_view, local_views


@torch.inference_mode()
def extract(model, records, name):

    features = []

    for i, row in enumerate(records):

        with Image.open(ROOT / row["image_path"]) as img:
            image = ImageOps.exif_transpose(img)
            image = image.convert("RGB")

        global_view, local_views = get_views(image)

        global_feature = model(
            global_view.unsqueeze(0).to(DEVICE)
        )

        local_features = model(
            local_views.to(DEVICE)
        )

        feature = torch.cat([
            global_feature.flatten(),
            local_features.mean(0),
            local_features.max(0).values
        ])

        features.append(feature.cpu().numpy())

        if (i + 1) % 50 == 0 or i + 1 == len(records):
            print(
                f"{name}: {i+1}/{len(records)}",
                flush=True
            )

    return np.stack(features)


def extract_backbone(builder, weights, name):

    model = builder(weights=weights)

    if name == "resnet18":
        model.fc = nn.Identity()
    else:
        model.classifier = nn.Identity()

    model.requires_grad_(False)
    model.to(DEVICE).eval()

    x_train = extract(model, train, name + " train")
    x_val = extract(model, val, name + " validation")

    del model

    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    np.save(OUT / (name + "_train.npy"), x_train)
    np.save(OUT / (name + "_val.npy"), x_val)

    return x_train, x_val


print("DEVICE:", DEVICE, flush=True)

r_train, r_val = extract_backbone(
    resnet18,
    ResNet18_Weights.DEFAULT,
    "resnet18"
)

e_train, e_val = extract_backbone(
    efficientnet_b0,
    EfficientNet_B0_Weights.DEFAULT,
    "efficientnet_b0"
)

x_train = np.concatenate([r_train, e_train], axis=1)
x_val = np.concatenate([r_val, e_val], axis=1)

y_train = np.array([
    int(r["class_id"]) for r in train
])

y_val = np.array([
    int(r["class_id"]) for r in val
])

groups = np.array([
    r["building_id"] for r in train
])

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
            "svc__C": [0.001, 0.01, 0.1, 1]
        },
        {
            "svc__kernel": ["rbf"],
            "svc__C": [0.1, 1, 10],
            "svc__gamma": ["scale"]
        }
    ],
    scoring="f1_macro",
    cv=cv,
    n_jobs=1,
    verbose=2,
    refit=True
)

print("\nSVM EGITIMI BASLIYOR", flush=True)

search.fit(x_train, y_train, groups=groups)

pred = search.predict(x_val)

report = classification_report(
    y_val,
    pred,
    labels=[0, 1, 2, 3],
    target_names=CLASSES,
    digits=4,
    zero_division=0
)

metrics = {
    "cv_macro_f1": float(search.best_score_),
    "validation_macro_f1": float(
        f1_score(y_val, pred, average="macro")
    ),
    "validation_macro_recall": float(
        recall_score(
            y_val, pred,
            average="macro",
            zero_division=0
        )
    ),
    "severe_recall": float(
        recall_score(
            y_val, pred,
            labels=[3],
            average=None,
            zero_division=0
        )[0]
    ),
    "accuracy": float(
        accuracy_score(y_val, pred)
    ),
    "best_params": search.best_params_
}

joblib.dump(
    search.best_estimator_,
    OUT / "multiscale_svm.joblib"
)

(OUT / "metrics.json").write_text(
    json.dumps(metrics, indent=4)
)

(OUT / "classification_report.txt").write_text(report)

np.savetxt(
    OUT / "confusion_matrix.csv",
    confusion_matrix(y_val, pred, labels=[0,1,2,3]),
    delimiter=",",
    fmt="%d"
)

print("\nCLASSIFICATION REPORT:")
print(report)

print("\nFINAL VALIDATION RESULTS:")
print(json.dumps(metrics, indent=4))

print("\nMULTISCALE EGITIM TAMAMLANDI!")
