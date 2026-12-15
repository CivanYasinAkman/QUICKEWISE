"""QUAKEWISE: Train a four-class head on frozen ResNet18 image features."""
import csv
import random
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset, TensorDataset
from torchvision.models import ResNet18_Weights, resnet18

ROOT = Path(__file__).resolve().parent
SEED = 42
CLASSES = ["no_visible_damage", "minor", "moderate", "severe_or_collapse"]


class Photos(Dataset):
    def __init__(self, records, transform):
        self.records = records
        self.transform = transform

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        row = self.records[index]
        with Image.open(ROOT / row["image_path"]) as image:
            pixels = self.transform(image.convert("RGB"))
        return pixels, int(row["class_id"])


@torch.no_grad()
def extract_features(records, backbone, transform, device):
    loader = DataLoader(Photos(records, transform), batch_size=8)
    features, labels = [], []
    for pixels, target in loader:
        features.append(backbone(pixels.to(device)).cpu())
        labels.append(target)
    return TensorDataset(torch.cat(features), torch.cat(labels))


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with (ROOT / "QUAKEWISE_image_splits_1000.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    weights = ResNet18_Weights.DEFAULT
    backbone = resnet18(weights=weights)
    size = backbone.fc.in_features
    backbone.fc = nn.Identity()
    backbone.to(device).eval()

    datasets = {}
    for split in ("train", "validation"):
        records = [row for row in rows if row["split"] == split]
        print(f"{split}: {len(records)} görüntünün özellikleri çıkarılıyor ({device})", flush=True)
        datasets[split] = extract_features(records, backbone, weights.transforms(), device)

    head = nn.Linear(size, len(CLASSES)).to(device)
    counts = torch.bincount(datasets["train"].tensors[1], minlength=len(CLASSES))
    loss_fn = nn.CrossEntropyLoss(weight=(counts.sum() / (len(CLASSES) * counts)).to(device))
    optimizer = torch.optim.AdamW(head.parameters(), lr=0.001)
    train = DataLoader(datasets["train"], batch_size=32, shuffle=True)
    x_val, y_val = datasets["validation"].tensors
    best = -1.0
    output = ROOT / "outputs_1000"
    output.mkdir(exist_ok=True)
    for epoch in range(1, 21):
        head.train()
        for features, labels in train:
            optimizer.zero_grad()
            loss = loss_fn(head(features.to(device)), labels.to(device))
            loss.backward()
            optimizer.step()

        head.eval()
        with torch.no_grad():
            predicted = head(x_val.to(device)).argmax(1).cpu()
        scores = []
        for k in range(len(CLASSES)):
            hits = ((predicted == k) & (y_val == k)).sum().item()
            total = (predicted == k).sum().item() + (y_val == k).sum().item()
            scores.append(2 * hits / max(total, 1))
        macro_f1 = sum(scores) / len(scores)
        print(f"Epoch {epoch:02d}/20 | validation macro-F1 = {macro_f1:.4f}", flush=True)
        if macro_f1 > best:
            best = macro_f1
            state = dict(backbone.state_dict())
            state.update({"fc." + key: value for key, value in head.state_dict().items()})
            tmp = output / "resnet18_best.tmp"
            torch.save({"model_state_dict": state, "class_names": CLASSES,
                        "epoch": epoch, "validation_macro_f1": best,
                        "weights": weights.name, "seed": SEED}, tmp)
            tmp.replace(output / "resnet18_best.pt")
    print(f"En iyi validation macro-F1: {best:.4f} | outputs_1000/resnet18_best.pt")


if __name__ == "__main__":
    main()
