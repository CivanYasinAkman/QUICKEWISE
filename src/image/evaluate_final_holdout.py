"""Evaluate the final QUAKEWISE checkpoint on the 100-image holdout."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLASSES = ("no_visible_damage", "minor", "moderate", "severe_or_collapse")
SPLIT = ROOT / "results/image/QUAKEWISE_image_splits_1000.csv"
MODEL = ROOT / "models/resnet18_finetuned.pt"


def load_holdout(split_path):
    with split_path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    holdout = [row for row in rows if row["split"] == "final_holdout"]
    ids = {row["building_id"] for row in holdout}
    names = {row["filename"] for row in holdout}
    if len(holdout) != 100 or len(ids) != 100 or len(names) != 100:
        raise ValueError("Expected 100 distinct images and buildings in final_holdout.")
    if any(row["building_id"] in ids or row["filename"] in names
           for row in rows if row["split"] != "final_holdout"):
        raise ValueError("An image or building in final_holdout also occurs in another split.")
    if any(int(row["class_id"]) not in range(len(CLASSES)) for row in holdout):
        raise ValueError("Unexpected class code in final_holdout.")
    return holdout


def calculate_metrics(counts):
    supports = [sum(row) for row in counts]
    totals = [sum(col) for col in zip(*counts)]
    correct = [counts[i][i] for i in range(len(CLASSES))]
    precision = [tp / max(1, n) for tp, n in zip(correct, totals)]
    recall = [tp / max(1, n) for tp, n in zip(correct, supports)]
    f1 = [2 * tp / max(1, actual + predicted)
          for tp, actual, predicted in zip(correct, supports, totals)]
    size = sum(supports)
    return {
        "model": "ResNet18 fine-tuned",
        "test_samples": size,
        "accuracy": sum(correct) / size,
        "macro_f1": sum(f1) / len(CLASSES),
        "macro_recall": sum(recall) / len(CLASSES),
        "macro_precision": sum(precision) / len(CLASSES),
        "severe_recall": recall[3],
    }


def evaluate(rows, image_root, checkpoint_path):
    import torch
    from PIL import Image
    from torchvision.models import ResNet18_Weights, resnet18

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if tuple(checkpoint["class_names"]) != CLASSES:
        raise ValueError("The checkpoint class order differs from the expected label mapping.")
    model = resnet18(weights=None, num_classes=len(CLASSES))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    transform = ResNet18_Weights[checkpoint["weights"]].transforms()

    counts = [[0] * len(CLASSES) for _ in CLASSES]
    predictions = []
    with torch.inference_mode():
        for row in rows:
            with Image.open(image_root / row["image_path"]) as photo:
                pixels = transform(photo.convert("RGB")).unsqueeze(0)
            confidence, predicted = model(pixels).softmax(dim=1)[0].max(dim=0)
            actual, guess = int(row["class_id"]), predicted.item()
            counts[actual][guess] += 1
            predictions.append((row["filename"], row["building_id"], CLASSES[actual],
                                CLASSES[guess], confidence.item()))
    return counts, predictions


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image-root", type=Path, required=True,
                        help="Parent directory for the relative image_path values in the split CSV.")
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--checkpoint", type=Path, default=MODEL)
    parser.add_argument("--out", type=Path, default=ROOT / "final-holdout-output")
    args = parser.parse_args()
    try:
        rows = load_holdout(args.split)
        missing = [row["image_path"] for row in rows
                   if not (args.image_root / row["image_path"]).is_file()]
        if missing:
            raise ValueError(f"{len(missing)} holdout photos missing. First missing file: {missing[0]}")
        counts, predictions = evaluate(rows, args.image_root, args.checkpoint)
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as error:
        parser.error(str(error))

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "final_predictions.csv",
              ("filename", "building_id", "actual_damage", "predicted_damage", "confidence"),
              predictions)
    write_csv(args.out / "final_confusion_matrix.csv", ("", *CLASSES),
              ((name, *row) for name, row in zip(CLASSES, counts)))
    metrics = calculate_metrics(counts)
    report = json.dumps(metrics, indent=2)
    (args.out / "final_metrics.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
