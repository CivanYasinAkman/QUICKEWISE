import csv
import random
import copy
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision.models import (
    efficientnet_b0,
    EfficientNet_B0_Weights,
    mobilenet_v3_large,
    MobileNet_V3_Large_Weights
)
from sklearn.metrics import (
    f1_score,
    recall_score,
    accuracy_score
)

from train_resnet18 import Photos

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs_alternatives"
OUT.mkdir(exist_ok=True)

SEED = 42
CLASSES = [
    "no_visible_damage",
    "minor",
    "moderate",
    "severe_or_collapse"
]

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

BATCH_SIZE = 4
HEAD_EPOCHS = 10
FINETUNE_EPOCHS = 8

random.seed(SEED)
torch.manual_seed(SEED)

with (ROOT / "QUAKEWISE_image_splits_1000.csv").open(
    encoding="utf-8-sig"
) as f:
    rows = list(csv.DictReader(f))

train = [r for r in rows if r["split"] == "train"]
val = [r for r in rows if r["split"] == "validation"]

assert len(train) == 750
assert len(val) == 75

counts = torch.bincount(
    torch.tensor([int(r["class_id"]) for r in train]),
    minlength=4
)

criterion = nn.CrossEntropyLoss(
    weight=(counts.sum() / (4 * counts)).to(DEVICE)
)


@torch.inference_mode()
def evaluate(model, loader):
    model.eval()
    actual = []
    predicted = []

    for images, labels in loader:
        guesses = model(images.to(DEVICE)).argmax(1)

        actual.extend(labels.tolist())
        predicted.extend(guesses.cpu().tolist())

    recalls = recall_score(
        actual, predicted,
        labels=[0, 1, 2, 3],
        average=None,
        zero_division=0
    )

    return {
        "macro_f1": float(f1_score(
            actual, predicted,
            labels=[0, 1, 2, 3],
            average="macro",
            zero_division=0
        )),
        "macro_recall": float(recalls.mean()),
        "severe_recall": float(recalls[3]),
        "accuracy": float(accuracy_score(
            actual, predicted
        ))
    }


def run_model(name, builder, weights):
    random.seed(SEED)
    torch.manual_seed(SEED)

    print("\n" + "=" * 55)
    print("MODEL:", name)
    print("DEVICE:", DEVICE)
    print("=" * 55, flush=True)

    transform = weights.transforms()

    train_loader = DataLoader(
        Photos(train, transform),
        batch_size=BATCH_SIZE,
        shuffle=True
    )

    val_loader = DataLoader(
        Photos(val, transform),
        batch_size=BATCH_SIZE
    )

    model = builder(weights=weights)

    in_features = model.classifier[-1].in_features

    model.classifier[-1] = nn.Linear(
        in_features, len(CLASSES)
    )

    model.requires_grad_(False)
    model.classifier.requires_grad_(True)
    model.to(DEVICE)

    best_f1 = -1.0
    best_state = None
    best_metrics = None

    history = []

    for phase, epochs in [
        ("baseline", HEAD_EPOCHS),
        ("fine_tuning", FINETUNE_EPOCHS)
    ]:

        if phase == "baseline":
            optimizer = torch.optim.AdamW(
                model.classifier.parameters(),
                lr=0.001
            )
        else:
            model.load_state_dict(best_state)
            model.features[-2:].requires_grad_(True)

            optimizer = torch.optim.AdamW([
                {
                    "params": model.features[-2:].parameters(),
                    "lr": 1e-5
                },
                {
                    "params": model.classifier.parameters(),
                    "lr": 5e-5
                }
            ])

        patience = 0

        for epoch in range(1, epochs + 1):

            # Keep batch normalization statistics fixed.
            model.eval()
            model.classifier.train()

            total_loss = 0.0

            for images, labels in train_loader:
                images = images.to(DEVICE)
                labels = labels.to(DEVICE)

                optimizer.zero_grad(set_to_none=True)

                loss = criterion(model(images), labels)
                loss.backward()
                optimizer.step()

                total_loss += loss.item() * labels.size(0)

            metrics = evaluate(model, val_loader)

            history.append({
                "phase": phase,
                "epoch": epoch,
                "train_loss": total_loss / len(train),
                **metrics
            })

            print(
                f"{phase} | Epoch {epoch}/{epochs} | "
                f"Loss={total_loss / len(train):.4f} | "
                f"F1={metrics['macro_f1']:.4f} | "
                f"Recall={metrics['macro_recall']:.4f} | "
                f"Severe Recall={metrics['severe_recall']:.4f}",
                flush=True
            )

            if metrics["macro_f1"] > best_f1:
                best_f1 = metrics["macro_f1"]
                best_metrics = metrics.copy()

                best_state = copy.deepcopy({
                    k: v.detach().cpu()
                    for k, v in model.state_dict().items()
                })

                checkpoint = {
                    "architecture": name,
                    "model_state_dict": best_state,
                    "class_names": CLASSES,
                    "weights": weights.name,
                    "phase": phase,
                    "epoch": epoch,
                    "seed": SEED,
                    "validation_macro_f1": best_f1,
                    "metrics": best_metrics
                }

                torch.save(
                    checkpoint,
                    OUT / f"{name}_best.pt"
                )

                patience = 0

            else:
                patience += 1

            if patience >= 4:
                print("Early stopping", flush=True)
                break

    with (OUT / f"{name}_history.csv").open(
        "w", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(history[0].keys())
        )
        writer.writeheader()
        writer.writerows(history)

    print("\nBEST RESULT:", name)
    print(best_metrics, flush=True)

    del model

    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return {
        "model": name,
        **best_metrics
    }


results = []

results.append(run_model(
    "efficientnet_b0",
    efficientnet_b0,
    EfficientNet_B0_Weights.DEFAULT
))

results.append(run_model(
    "mobilenet_v3_large",
    mobilenet_v3_large,
    MobileNet_V3_Large_Weights.DEFAULT
))

results.append({
    "model": "resnet18_previous_best",
    "macro_f1": 0.4813,
    "macro_recall": 0.4750,
    "severe_recall": 0.6333,
    "accuracy": 0.5067
})

results.sort(
    key=lambda x: x["macro_f1"],
    reverse=True
)

with (OUT / "model_comparison.csv").open(
    "w", newline=""
) as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0].keys())
    )
    writer.writeheader()
    writer.writerows(results)

print("\n========== FINAL COMPARISON ==========")

for r in results:
    print(
        f"{r['model']} | "
        f"F1={r['macro_f1']:.4f} | "
        f"Recall={r['macro_recall']:.4f} | "
        f"Severe Recall={r['severe_recall']:.4f} | "
        f"Accuracy={r['accuracy']:.4f}"
    )

print("\nBEST VALIDATION MODEL:", results[0]["model"])
print("Results saved in:", OUT)
