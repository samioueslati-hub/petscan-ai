"""
Merges multiple labeled image sources (dog skin images + cat skin images)
into one unified 7-class taxonomy, then re-splits the COMBINED pool into
train/val/test — not per-source splits merged together, since that would
risk uneven dog/cat representation between splits.

Each output filename is tagged with species (e.g. healthy_dog_00007.jpg)
so per-species accuracy can be checked later via evaluate.py without any
folder restructuring.

Usage:
    1. Edit DATASET_SOURCES below — one entry per labeled folder you have.
    2. Run: python prepare_dataset.py
"""

import shutil
import random
from pathlib import Path
from collections import defaultdict

# ---- EDIT THESE ----
OUTPUT_ROOT = Path(r"D:\My Staff\Test_v2")  # new folder — keeps the original dog-only split intact for comparison

DATASET_SOURCES = [
    {
        "root": Path(r"D:\My Staff\Test\Images\Dogs_skin"),
        "species": "dog",
        "class_map": {
            "Healthy": "healthy",
            "Fungal_infections": "fungal_infections",
            "Hypersensitivity&Allergic dermatitis": "hypersensitivity",
            "Ringworm": "ringworm",
            "Demodicosis": "demodicosis",
            "Dermatitis": "dermatitis",
            "Bacterial_dermatosis": "bacterial_dermatosis",
        },
    },
    {
        "root": Path(r"D:\My Staff\Test\Images\Cats_skin"),
        "species": "cat",
        "class_map": {
            "Healthy": "healthy",
            "Ringworm": "ringworm",
            "Flea_Allergy": "hypersensitivity",
            "Scabies": "demodicosis",  # caveat: sarcoptic mange, not demodectic — see chat notes
        },
    },
]

SPLIT_RATIOS = {"train": 0.8, "val": 0.1, "test": 0.1}
SEED = 42
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def collect_images_by_class():
    """Walks every configured source and buckets (path, species) by unified class name."""
    buckets: dict[str, list[tuple[Path, str]]] = defaultdict(list)

    for source in DATASET_SOURCES:
        root: Path = source["root"]
        species: str = source["species"]
        class_map: dict[str, str] = source["class_map"]

        if not root.exists():
            print(f"[error] Source root does not exist, skipping: {root}")
            continue

        for class_dir in root.iterdir():
            if not class_dir.is_dir():
                continue
            unified = class_map.get(class_dir.name)
            if unified is None:
                print(f"[skip] Unmapped folder in {species} source: {class_dir}")
                continue
            for img in class_dir.iterdir():
                if img.suffix.lower() in IMAGE_EXTS:
                    buckets[unified].append((img, species))

    return buckets


def split_and_copy(buckets):
    random.seed(SEED)
    for class_name, items in buckets.items():
        items = items.copy()
        random.shuffle(items)

        n = len(items)
        n_train = int(n * SPLIT_RATIOS["train"])
        n_val = int(n * SPLIT_RATIOS["val"])

        split_map = {
            "train": items[:n_train],
            "val": items[n_train:n_train + n_val],
            "test": items[n_train + n_val:],
        }

        for split_name, split_items in split_map.items():
            out_dir = OUTPUT_ROOT / split_name / class_name
            out_dir.mkdir(parents=True, exist_ok=True)
            for i, (src, species) in enumerate(split_items):
                dst = out_dir / f"{class_name}_{species}_{i:05d}{src.suffix.lower()}"
                shutil.copy2(src, dst)

        dog_count = sum(1 for _, s in items if s == "dog")
        cat_count = sum(1 for _, s in items if s == "cat")
        print(f"{class_name:22s} total={n:5d} (dog={dog_count:5d}, cat={cat_count:5d})  "
              f"train={len(split_map['train']):5d}  val={len(split_map['val']):5d}  test={len(split_map['test']):5d}")


def main():
    print("Scanning all sources...\n")
    buckets = collect_images_by_class()

    if not buckets:
        print("No images found — check DATASET_SOURCES paths.")
        return

    print("\nWarnings:")
    for k, v in buckets.items():
        cat_n = sum(1 for _, s in v if s == "cat")
        if cat_n < 50:
            print(f"  [!] '{k}' has only {cat_n} cat images — expect weak cat-specific accuracy on this class")

    print("\nSplitting and copying files...\n")
    split_and_copy(buckets)
    print("\nDone. Unified dog+cat dataset written to:", OUTPUT_ROOT)


if __name__ == "__main__":
    main()