"""Evaluate the saved QUAKEWISE model on the held-out building photos."""
import csv
from pathlib import Path

import torch
from torch.utils.data import DataLoader
from torchvision.models import ResNet18_Weights, resnet18

from train_resnet18 import Photos

ROOT = Path(__file__).resolve().parent


def main():
    out = ROOT / "outputs"
    checkpoint = torch.load(out / "resnet18_finetuned.pt", map_location="cpu", weights_only=True)
    out = out / "finetuned"
    out.mkdir(exist_ok=True)
    names = checkpoint["class_names"]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = resnet18(weights=None, num_classes=len(names))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device).eval()
    with (ROOT / "QUAKEWISE_image_splits.csv").open(encoding="utf-8-sig") as f:
        rows = [row for row in csv.DictReader(f) if row["split"] == "test"]
    if len(rows) != 75 or len({r["building_id"] for r in rows}) != 75:
        raise ValueError("Test kümesinde 75 farklı bina bekleniyor.")
    transform = ResNet18_Weights[checkpoint["weights"]].transforms()
    loader = DataLoader(Photos(rows, transform), batch_size=8, shuffle=False)
    counts = torch.zeros(len(names), len(names), dtype=torch.int64)
    predictions = []
    with torch.inference_mode():
        for pixels, actual in loader:
            guessed = model(pixels.to(device)).argmax(1).cpu()
            for target, prediction in zip(actual.tolist(), guessed.tolist()):
                counts[target, prediction] += 1
                predictions.append(prediction)
    with (out / "test_predictions.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["building_id", "filename", "actual_class", "predicted_class"])
        for row, predicted in zip(rows, predictions):
            writer.writerow([row["building_id"], row["filename"], row["class_id"], predicted])
    with (out / "test_confusion_matrix.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["actual/predicted"] + names)
        for name, row in zip(names, counts.tolist()):
            writer.writerow([name] + row)
    scores = []
    for idx, name in enumerate(names):
        tp = counts[idx, idx].item()
        actual = counts[idx].sum().item()
        predicted = counts[:, idx].sum().item()
        f1 = 2 * tp / max(1, actual + predicted)
        scores.append(f1)
        print(f"{name}: recall={tp/max(1,actual):.4f}, F1={f1:.4f}, n={actual}")
    correct = counts.diag().sum().item()
    print(f"Test accuracy: {correct/len(rows):.4f} ({correct}/{len(rows)})")
    print(f"Test macro-F1: {sum(scores)/len(scores):.4f}")


if __name__ == "__main__":
    main()
