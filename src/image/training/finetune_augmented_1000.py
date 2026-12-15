"""Second experiment: fine-tune layer4 and fc from the best frozen baseline."""
import csv
from pathlib import Path

import torch
from torch import nn
from torchvision import transforms
from torch.utils.data import DataLoader
from torchvision.models import ResNet18_Weights, resnet18

from train_resnet18_1000 import Photos

ROOT = Path(__file__).resolve().parent


@torch.inference_mode()
def validation_f1(model, loader, device, classes):
    model.eval()
    matrix = torch.zeros((classes, classes), dtype=torch.long)
    for images, labels in loader:
        guesses = model(images.to(device)).argmax(1).cpu()
        matrix += torch.bincount(labels * classes + guesses, minlength=classes**2).reshape(classes, classes)
    totals = matrix.sum(0) + matrix.sum(1)
    return (2.0 * matrix.diag().double() / totals.clamp_min(1)).mean().item()


def main():
    out = ROOT / "outputs_1000"
    baseline = torch.load(out / "resnet18_best.pt", map_location="cpu", weights_only=True)
    torch.manual_seed(baseline["seed"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    classes = len(baseline["class_names"])
    model = resnet18(weights=None, num_classes=classes)
    model.load_state_dict(baseline["model_state_dict"])
    model.requires_grad_(False)
    model.layer4.requires_grad_(True)
    model.fc.requires_grad_(True)
    model.to(device)
    transform = ResNet18_Weights[baseline["weights"]].transforms()
    with (ROOT / "QUAKEWISE_image_splits_1000.csv").open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    train = [r for r in rows if r["split"] == "train"]
    val = [r for r in rows if r["split"] == "validation"]
    if len(train) != 750 or len(val) != 75:
        raise ValueError("Expected 750 training and 75 validation buildings")
    train_transform = transforms.Compose([
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.ColorJitter(
            brightness=0.15,
            contrast=0.15,
            saturation=0.10
        ),
        transform
    ])

    train_loader = DataLoader(Photos(train, train_transform), batch_size=4, shuffle=True)
    val_loader = DataLoader(Photos(val, transform), batch_size=4)
    counts = torch.bincount(torch.tensor([int(r["class_id"]) for r in train]), minlength=classes)
    criterion = nn.CrossEntropyLoss(weight=(counts.sum() / (classes * counts)).to(device))
    optimizer = torch.optim.AdamW([{"params": model.layer4.parameters(), "lr": 1e-5},
                                   {"params": model.fc.parameters(), "lr": 5e-5}])
    best = -1.0
    best_epoch = 0
    for epoch in range(1, 9):
        # Keep batch-normalization running statistics fixed for small batches.
        # Gradients still update the unfrozen convolution, BN affine and head weights.
        model.eval()
        total_loss = 0.0
        for images, labels in train_loader:
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(images.to(device)), labels.to(device))
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * labels.size(0)
        print(f"Training loss: {total_loss / len(train):.4f}", flush=True)
        score = validation_f1(model, val_loader, device, classes)
        print(f"Epoch {epoch}/8 | validation macro-F1 = {score:.4f}", flush=True)
        if score > best:
            best, best_epoch = score, epoch
            checkpoint = dict(baseline, epoch=epoch, validation_macro_f1=score,
                              model_state_dict=model.state_dict(), experiment="layer4_and_fc_augmentation")
            temp = out / "resnet18_augmented.tmp"
            torch.save(checkpoint, temp)
            temp.replace(out / "resnet18_augmented.pt")
        if epoch - best_epoch >= 3:
            break
    first = baseline["validation_macro_f1"]
    print(f"İlk model: {first:.4f} | İkinci model: {best:.4f}")
    print("Seçilen:", "resnet18_augmented.pt" if best > first + 1e-9 else "resnet18_best.pt")


if __name__ == "__main__":
    main()
