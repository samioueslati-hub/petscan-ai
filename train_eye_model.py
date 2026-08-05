"""
PetScan AI - Eye Model Training (COCO annotations, FULL IMAGES — not cropped)

IMPORTANT: this script deliberately does NOT crop to the annotated bounding
box anymore. The production API sends whatever full photo the user uploads,
with no eye-detection/cropping step in front of the model. Training on
bbox-cropped close-ups while serving full photos created a severe
train/inference distribution mismatch (confident but meaningless
predictions) — see chat history. If you ever add a real crop/detection step
to the production pipeline, this script (and crop_to_bbox below) would need
to be flipped back on to match.

Usage:
    python train_eye_model.py

Exports the trained model directly to the backend's deployment path
(backend/app/ml_models/eye/model.onnx) — no manual copy step required.
"""

import os
import json
import random
import datetime
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from torchvision import transforms, models
from PIL import Image
from tqdm import tqdm
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

# ------------------------------
# CONFIGURATION
# ------------------------------
class Config:
    # Paths
    COCO_JSON = r"D:\My Staff\Test\Images\Cats_eye\_annotations.coco.json"   # annotation file
    IMAGE_FOLDER = r"D:\My Staff\Test\Images\Cats_eye"                        # folder containing the actual .jpg images
    OUTPUT_DIR = r"D:\My Staff\Output\eye"

    # Where the FastAPI backend actually reads model.onnx from at runtime.
    # Populated automatically at export time — do not copy files manually.
    DEPLOYMENT_PATH = r"D:\My Staff\Vet App\petscan_ai\backend\app\ml_models\eye\model.onnx"

    # Training hyperparameters
    IMAGE_SIZE = 224
    BATCH_SIZE = 32
    NUM_EPOCHS = 40
    LEARNING_RATE = 1e-4
    WEIGHT_DECAY = 1e-4
    EARLY_STOPPING_PATIENCE = 10
    VAL_SPLIT = 0.2
    NUM_WORKERS = 0
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
    MIXED_PRECISION = True if DEVICE == "cuda" else False

    # Whether to crop each image to its annotated bounding box before
    # resizing. MUST match what production actually does at inference time.
    # Production currently sends full, uncropped photos -> keep this False.
    CROP_TO_BBOX = False

    # Class names (from COCO categories)
    CLASS_NAMES = ["Blepharitis", "Eyelid Tumor", "Healthy", "Nuclear Sclerosis"]
    DISPLAY_NAMES = {c: c for c in CLASS_NAMES}

    @classmethod
    def get_output_dir(cls):
        os.makedirs(cls.OUTPUT_DIR, exist_ok=True)
        return cls.OUTPUT_DIR

# ------------------------------
# DATASET: reads COCO, optionally crops to bounding boxes
# ------------------------------
class EyeCocoDataset(Dataset):
    def __init__(self, root_dir, transform=None, split='train', val_split=0.2, crop_to_bbox=False):
        self.root_dir = root_dir
        self.transform = transform
        self.split = split
        self.crop_to_bbox = crop_to_bbox

        # Load COCO
        with open(os.path.join(root_dir, Config.COCO_JSON), 'r') as f:
            self.coco = json.load(f)

        # Build category id -> name mapping (only those in CLASS_NAMES)
        self.name_to_idx = {name: idx for idx, name in enumerate(Config.CLASS_NAMES)}
        self.idx_to_name = {idx: name for name, idx in self.name_to_idx.items()}

        # Group annotations by image_id
        self.img_to_anns = {}
        for ann in self.coco['annotations']:
            img_id = ann['image_id']
            cat_name = self._get_cat_name(ann['category_id'])
            if cat_name is None:
                continue
            self.img_to_anns.setdefault(img_id, []).append({
                'bbox': ann['bbox'],          # [x, y, width, height] — kept even when unused,
                                               # in case crop_to_bbox is re-enabled later.
                'category_id': ann['category_id'],
                'class_name': cat_name,
                'label': self.name_to_idx[cat_name]
            })

        # Build list of image entries
        self.images = []
        for img in self.coco['images']:
            img_id = img['id']
            if img_id not in self.img_to_anns:
                continue
            # Use the first annotation (or you can choose the largest box)
            ann = self.img_to_anns[img_id][0]
            self.images.append({
                'file_name': img['file_name'],
                'image_id': img_id,
                'bbox': ann['bbox'],
                'label': ann['label'],
                'class_name': ann['class_name']
            })

        # Split per class (stratified)
        self._split(val_split)

    def _get_cat_name(self, cat_id):
        for cat in self.coco['categories']:
            if cat['id'] == cat_id and cat['name'] in self.name_to_idx:
                return cat['name']
        return None

    def _split(self, val_split):
        class_samples = {idx: [] for idx in range(len(Config.CLASS_NAMES))}
        for sample in self.images:
            class_samples[sample['label']].append(sample)

        self.train_samples = []
        self.val_samples = []
        for label, samples in class_samples.items():
            random.shuffle(samples)
            split_idx = int(len(samples) * (1 - val_split))
            self.train_samples.extend(samples[:split_idx])
            self.val_samples.extend(samples[split_idx:])

        if self.split == 'train':
            self.samples = self.train_samples
        else:
            self.samples = self.val_samples

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        img_path = os.path.join(self.root_dir, sample['file_name'])
        image = Image.open(img_path).convert('RGB')

        if self.crop_to_bbox:
            # Only used if Config.CROP_TO_BBOX is deliberately re-enabled to
            # match a future production crop/detection step. Currently OFF —
            # see module docstring.
            x, y, w, h = sample['bbox']
            x, y, w, h = int(x), int(y), int(w), int(h)
            image = image.crop((x, y, x + w, y + h))

        if self.transform:
            image = self.transform(image)

        return {'image': image, 'label': sample['label'], 'class_name': sample['class_name']}

# ------------------------------
# TRANSFORMS
# ------------------------------
def get_transforms():
    train_transforms = transforms.Compose([
        transforms.Resize((Config.IMAGE_SIZE, Config.IMAGE_SIZE)),
        transforms.RandomRotation(degrees=30),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.3),
        transforms.RandomAffine(degrees=0, translate=(0.15, 0.15), scale=(0.8, 1.2)),
        transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2, hue=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    val_transforms = transforms.Compose([
        transforms.Resize((Config.IMAGE_SIZE, Config.IMAGE_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    return train_transforms, val_transforms

# ------------------------------
# MODEL
# ------------------------------
class EyeClassifier(nn.Module):
    def __init__(self, num_classes=4, backbone='efficientnet_b0'):
        super().__init__()
        if backbone == 'efficientnet_b0':
            self.backbone = models.efficientnet_b0(pretrained=True)
            feat_dim = self.backbone.classifier[1].in_features
            self.backbone.classifier = nn.Identity()
        else:
            raise ValueError(f"Unsupported backbone: {backbone}")

        self.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(feat_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, num_classes)
        )

    def forward(self, x):
        features = self.backbone(x)
        return self.classifier(features)

# ------------------------------
# TRAINING FUNCTIONS
# ------------------------------
def train_one_epoch(model, loader, criterion, optimizer, scaler=None):
    model.train()
    total_loss = 0
    correct = 0
    total = 0
    pbar = tqdm(loader, desc='Training')
    for batch in pbar:
        images = batch['image'].to(Config.DEVICE)
        labels = batch['label'].to(Config.DEVICE)

        optimizer.zero_grad()
        if scaler:
            with torch.cuda.amp.autocast():
                outputs = model(images)
                loss = criterion(outputs, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

        total_loss += loss.item()
        _, preds = outputs.max(1)
        total += labels.size(0)
        correct += preds.eq(labels).sum().item()
        pbar.set_postfix({'loss': loss.item(), 'acc': 100. * correct / total})
    return total_loss / len(loader), 100. * correct / total

def validate(model, loader, criterion):
    model.eval()
    total_loss = 0
    correct = 0
    total = 0
    all_preds = []
    all_labels = []
    with torch.no_grad():
        for batch in tqdm(loader, desc='Validating'):
            images = batch['image'].to(Config.DEVICE)
            labels = batch['label'].to(Config.DEVICE)
            outputs = model(images)
            loss = criterion(outputs, labels)
            total_loss += loss.item()
            _, preds = outputs.max(1)
            total += labels.size(0)
            correct += preds.eq(labels).sum().item()
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
    return total_loss / len(loader), 100. * correct / total, all_preds, all_labels

# ------------------------------
# ONNX EXPORT + DEPLOYMENT MANIFEST
# ------------------------------
def export_onnx(model, output_path):
    """Exports the model to ONNX at the given path (creates parent dirs)."""
    model.eval()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    dummy_input = torch.randn(1, 3, Config.IMAGE_SIZE, Config.IMAGE_SIZE).to(Config.DEVICE)
    torch.onnx.export(
        model, dummy_input, output_path,
        export_params=True, opset_version=11,
        do_constant_folding=True,
        input_names=['input'], output_names=['output'],
        dynamic_axes={'input': {0: 'batch_size'}, 'output': {0: 'batch_size'}}
    )
    print(f"✅ ONNX model saved to: {output_path}")


def write_deployment_manifest(output_path, val_acc):
    """
    Writes a small JSON file next to the deployed .onnx model recording
    what produced it, so a future 'is this model stale?' question can be
    answered by reading a file instead of guessing from timestamps.
    """
    manifest_path = os.path.join(os.path.dirname(output_path), 'model_manifest.json')
    manifest = {
        'task': 'eye',
        'species': 'cat',  # dataset used is Cats_eye; update if/when a dog eye dataset is added
        'class_names': Config.CLASS_NAMES,
        'trained_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'best_val_acc': val_acc,
        'source_data_root': str(Config.IMAGE_FOLDER),
        'training_script': 'train_eye_model.py',
        'image_size': Config.IMAGE_SIZE,
        'crop_to_bbox': Config.CROP_TO_BBOX,
    }
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"📝 Deployment manifest written to: {manifest_path}")

# ------------------------------
# MAIN
# ------------------------------
def main():
    # Fix randomness for reproducibility
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)

    print("🐾 Eye Model Training (COCO, FULL IMAGES — no bbox cropping)")
    print("=" * 60)
    print(f"Device: {Config.DEVICE}")
    print(f"Classes: {Config.CLASS_NAMES}")
    print(f"Crop to bbox: {Config.CROP_TO_BBOX}  (should be False unless production adds a crop step)")
    print(f"Output dir: {Config.get_output_dir()}")
    print(f"Deployment path: {Config.DEPLOYMENT_PATH}")

    # 1. Prepare datasets & loaders
    train_transforms, val_transforms = get_transforms()

    train_dataset = EyeCocoDataset(
        root_dir=os.path.dirname(Config.COCO_JSON),
        transform=train_transforms,
        split='train',
        val_split=Config.VAL_SPLIT,
        crop_to_bbox=Config.CROP_TO_BBOX
    )
    val_dataset = EyeCocoDataset(
        root_dir=os.path.dirname(Config.COCO_JSON),
        transform=val_transforms,
        split='val',
        val_split=Config.VAL_SPLIT,
        crop_to_bbox=Config.CROP_TO_BBOX
    )

    # Class weights for balanced sampling
    class_counts = {idx: 0 for idx in range(len(Config.CLASS_NAMES))}
    for sample in train_dataset.samples:
        class_counts[sample['label']] += 1

    print("\nClass distribution (train):")
    for name, idx in train_dataset.name_to_idx.items():
        print(f"  {name}: {class_counts[idx]} images")

    class_weights = [1.0 / (class_counts[i] + 1e-6) for i in range(len(Config.CLASS_NAMES))]
    sample_weights = [class_weights[sample['label']] for sample in train_dataset.samples]
    sampler = WeightedRandomSampler(sample_weights, num_samples=len(train_dataset), replacement=True)

    train_loader = DataLoader(
        train_dataset,
        batch_size=Config.BATCH_SIZE,
        sampler=sampler,
        num_workers=Config.NUM_WORKERS,
        pin_memory=True,
        prefetch_factor=2 if Config.NUM_WORKERS > 0 else None,
        persistent_workers=Config.NUM_WORKERS > 0
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=Config.BATCH_SIZE * 2,
        shuffle=False,
        num_workers=Config.NUM_WORKERS,
        pin_memory=True
    )

    print(f"\nTrain samples: {len(train_dataset)}, Val samples: {len(val_dataset)}")

    # 2. Model
    model = EyeClassifier(num_classes=len(Config.CLASS_NAMES)).to(Config.DEVICE)
    print(f"\nModel: EfficientNet-B0")

    # 3. Loss, optimizer, scheduler
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    optimizer = optim.AdamW(model.parameters(), lr=Config.LEARNING_RATE, weight_decay=Config.WEIGHT_DECAY)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=5, min_lr=1e-6)

    scaler = torch.cuda.amp.GradScaler() if Config.MIXED_PRECISION else None

    # 4. Training loop
    best_val_acc = 0.0
    best_model_state = None
    epochs_no_improve = 0
    train_losses, val_losses = [], []
    train_accs, val_accs = [], []

    for epoch in range(1, Config.NUM_EPOCHS + 1):
        print(f"\nEpoch {epoch}/{Config.NUM_EPOCHS}")
        train_loss, train_acc = train_one_epoch(model, train_loader, criterion, optimizer, scaler)
        val_loss, val_acc, _, _ = validate(model, val_loader, criterion)
        scheduler.step(val_loss)

        train_losses.append(train_loss)
        val_losses.append(val_loss)
        train_accs.append(train_acc)
        val_accs.append(val_acc)

        print(f"  Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%")
        print(f"  Val Loss:   {val_loss:.4f}, Val Acc:   {val_acc:.2f}%")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_model_state = model.state_dict().copy()
            epochs_no_improve = 0
            torch.save({
                'epoch': epoch,
                'model_state_dict': best_model_state,
                'optimizer_state_dict': optimizer.state_dict(),
                'val_acc': val_acc,
                'class_names': Config.CLASS_NAMES,
                'display_names': Config.DISPLAY_NAMES,
                'crop_to_bbox': Config.CROP_TO_BBOX,
            }, os.path.join(Config.OUTPUT_DIR, 'best_model.pth'))
            print("  ✅ New best model saved.")
        else:
            epochs_no_improve += 1
            print(f"  ⏳ No improvement for {epochs_no_improve} epochs.")

        if epochs_no_improve >= Config.EARLY_STOPPING_PATIENCE:
            print(f"🛑 Early stopping triggered.")
            break

    # 5. Load best model and evaluate
    if best_model_state is not None:
        model.load_state_dict(best_model_state)

    _, final_val_acc, all_preds, all_labels = validate(model, val_loader, criterion)
    print(f"\n🏆 Final validation accuracy: {final_val_acc:.2f}%")

    # Classification report
    target_names = Config.CLASS_NAMES
    report = classification_report(all_labels, all_preds, target_names=target_names, output_dict=True)
    print("\nClassification Report:")
    for name in target_names:
        if name in report:
            print(f"  {name}: precision={report[name]['precision']:.3f}, recall={report[name]['recall']:.3f}, f1={report[name]['f1-score']:.3f}")

    # Confusion matrix
    cm = confusion_matrix(all_labels, all_preds)
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=[Config.DISPLAY_NAMES.get(n, n) for n in target_names],
                yticklabels=[Config.DISPLAY_NAMES.get(n, n) for n in target_names])
    plt.title('Confusion Matrix - Eye Model (COCO, full images)')
    plt.xlabel('Predicted')
    plt.ylabel('True')
    plt.tight_layout()
    plt.savefig(os.path.join(Config.OUTPUT_DIR, 'confusion_matrix.png'))
    plt.close()

    # Training curves
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    ax1.plot(train_losses, label='Train Loss')
    ax1.plot(val_losses, label='Val Loss')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.legend()
    ax1.grid(True)

    ax2.plot(train_accs, label='Train Acc')
    ax2.plot(val_accs, label='Val Acc')
    ax2.axhline(y=best_val_acc, color='green', linestyle='--', label=f'Best Val Acc: {best_val_acc:.2f}%')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Accuracy (%)')
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout()
    plt.savefig(os.path.join(Config.OUTPUT_DIR, 'training_curves.png'))
    plt.close()

    # 6. Export directly to the backend's deployment path + write manifest
    print("\n💾 Exporting model directly to deployment path...")
    print(f"   Target: {Config.DEPLOYMENT_PATH}")
    try:
        export_onnx(model, Config.DEPLOYMENT_PATH)
        write_deployment_manifest(Config.DEPLOYMENT_PATH, best_val_acc)
    except Exception as e:
        print(f"   ⚠️ ONNX export/deploy failed: {e}")
        print(f"   Model weights are still safe at: {os.path.join(Config.OUTPUT_DIR, 'best_model.pth')}")
        raise

    print(f"\n✅ Training complete. Deployed ONNX model: {Config.DEPLOYMENT_PATH}")
    print(f"   Checkpoint + plots saved in {Config.OUTPUT_DIR}")


if __name__ == "__main__":
    main()