import csv
from pathlib import Path

import torch
from PIL import Image
from torchvision.models import resnet18, ResNet18_Weights

ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = ROOT / "models/resnet18_finetuned.pt"
MANIFEST = ROOT / "data/images/image_manifest.csv"
OUTPUT = ROOT / "data/images/image_predictions.csv"

CLASSES = [
    "no_visible_damage",
    "minor",
    "moderate",
    "severe_or_collapse"
]

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location="cpu",
    weights_only=True
)

assert checkpoint["class_names"] == CLASSES

model = resnet18(weights=None, num_classes=4)
model.load_state_dict(checkpoint["model_state_dict"])
model.to(device).eval()

transform = ResNet18_Weights[
    checkpoint["weights"]
].transforms()

with MANIFEST.open(encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

expected_ids = {f"B{i:03d}" for i in range(1, 31)}

assert len(rows) == 30
assert {r["building_id"] for r in rows} == expected_ids

predictions = []
details = []

print("DEVICE:", device)

with torch.inference_mode():
    for row in rows:

        path = ROOT / row["photo_path"]

        with Image.open(path) as img:
            x = transform(img.convert("RGB"))

        probabilities = model(
            x.unsqueeze(0).to(device)
        ).softmax(dim=1)

        score, prediction = probabilities.max(1)

        damage = int(prediction.item())

        predictions.append({
            "building_id": row["building_id"],
            "predicted_damage": damage
        })

        details.append({
            "building_id": row["building_id"],
            "original_label": row["original_label"],
            "predicted_damage": damage,
            "predicted_label": CLASSES[damage],
            "confidence": round(score.item(), 4)
        })

        print(
            row["building_id"],
            "| Predicted:", CLASSES[damage],
            "| Confidence:", round(score.item(), 4)
        )

with OUTPUT.open("w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["building_id", "predicted_damage"]
    )
    writer.writeheader()
    writer.writerows(predictions)

detail_path = ROOT / "results/image/scenario_predictions.csv"
detail_path.parent.mkdir(parents=True, exist_ok=True)

with detail_path.open("w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(details[0].keys())
    )
    writer.writeheader()
    writer.writerows(details)

print("\nToplam tahmin:", len(predictions))
print("TAHMINLER TAMAMLANDI!")
print("CSV:", OUTPUT)
