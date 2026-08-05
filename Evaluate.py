"""
Evaluates the trained model on the held-out test set (never seen during
training or checkpoint selection) and reports per-class precision/recall/F1
plus a confusion matrix. Overall accuracy alone can hide a model that's
failing badly on one or two classes (e.g. bacterial_dermatosis, our
smallest class) while looking great in aggregate.

Usage:
    pip install scikit-learn
    python evaluate.py
"""

import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from torchvision.models import efficientnet_v2_s
from sklearn.metrics import classification_report, confusion_matrix


def species_from_path(path: str) -> str:
    """Filenames are tagged like bacterial_dermatosis_dog_00007.jpg —
    species is always the token right before the zero-padded index,
    regardless of how many underscores are in the class name itself."""
    stem = Path(path).stem
    parts = stem.split("_")
    return parts[-2] if len(parts) >= 2 else "unknown"

# ---- EDIT THESE (should match train.py) ----
DATA_ROOT = Path(r"D:\My Staff\Test_v2")
MODEL_DIR = Path(r"D:\My Staff\Vet App\models")
IMAGE_SIZE = 224
BATCH_SIZE = 32

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def main():
    with open(MODEL_DIR / "class_to_idx.json") as f:
        class_to_idx = json.load(f)
    idx_to_class = {v: k for k, v in class_to_idx.items()}
    class_names = [idx_to_class[i] for i in range(len(idx_to_class))]

    eval_tf = transforms.Compose([
        transforms.Resize(int(IMAGE_SIZE * 1.14)),
        transforms.CenterCrop(IMAGE_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    test_ds = datasets.ImageFolder(DATA_ROOT / "test", transform=eval_tf)
    # Sanity check: ImageFolder assigns indices alphabetically, same as during training,
    # but verify they actually line up before trusting any results.
    assert test_ds.class_to_idx == class_to_idx, (
        "Class index mapping mismatch between training and test set! "
        f"train={class_to_idx} test={test_ds.class_to_idx}"
    )

    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False)

    model = efficientnet_v2_s(weights=None)
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = torch.nn.Linear(in_features, len(class_names))
    model.load_state_dict(torch.load(MODEL_DIR / "best_model.pt", map_location=DEVICE))
    model.to(DEVICE)
    model.eval()

    # test_ds.samples preserves order matching shuffle=False, so we can zip
    # predictions back up with each file's path to recover its species tag.
    species_list = [species_from_path(path) for path, _ in test_ds.samples]

    all_preds, all_labels = [], []
    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(DEVICE)
            outputs = model(images)
            preds = outputs.argmax(1).cpu()
            all_preds.extend(preds.tolist())
            all_labels.extend(labels.tolist())

    print(f"Test set size: {len(all_labels)}\n")

    print("=== Overall (dog + cat combined) ===")
    print(classification_report(all_labels, all_preds, target_names=class_names, digits=3))

    print("Confusion matrix (rows = true class, columns = predicted class):")
    cm = confusion_matrix(all_labels, all_preds)
    header = "".join(f"{name[:10]:>12s}" for name in class_names)
    print(f"{'':22s}{header}")
    for i, row in enumerate(cm):
        row_str = "".join(f"{v:12d}" for v in row)
        print(f"{class_names[i]:22s}{row_str}")

    # Per-species breakdown — this is the part that actually tells us whether
    # cats are being screened reliably, since overall accuracy can hide a
    # species-specific weakness the same way it hid bacterial_dermatosis earlier.
    for species in ("dog", "cat"):
        idx = [i for i, s in enumerate(species_list) if s == species]
        if not idx:
            continue
        species_labels = [all_labels[i] for i in idx]
        species_preds = [all_preds[i] for i in idx]
        present_classes = sorted(set(species_labels) | set(species_preds))
        present_names = [class_names[i] for i in present_classes]

        print(f"\n=== {species.upper()} only (n={len(idx)}) ===")
        print(classification_report(
            species_labels, species_preds,
            labels=present_classes, target_names=present_names,
            digits=3, zero_division=0,
        ))


if __name__ == "__main__":
    main()