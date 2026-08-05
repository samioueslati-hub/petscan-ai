"""
PetScan AI - Unified Training Script
Supports: Skin & Eye conditions, Dogs & Cats

Usage:
1. Set Config.TASK = 'skin' or 'eye'
2. Set Config.SPECIES = 'dog' or 'cat' (or 'both' for eye)
3. Set Config.DATA_ROOT and Config.OUTPUT_DIR
4. Run: python training.py

Exports the trained model directly to the backend's deployment path
(backend/app/ml_models/...) — no manual copy step required.

Author: PetScan AI Team
Date: 2026
"""

import os
import json
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
import torchvision.transforms as transforms
import timm
from torch.optim.lr_scheduler import ReduceLROnPlateau
import numpy as np
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import warnings
warnings.filterwarnings('ignore')
from pathlib import Path
import random
import datetime
from PIL import Image

# ============================================================
# CONFIGURATION
# ============================================================

class Config:
    # ===== Paths =====
    DATA_ROOT = r"D:\My Staff\Test\Images"
    OUTPUT_DIR = r"D:\My Staff\Output"

    # ===== Deployment paths =====
    # Where the FastAPI backend actually reads model.onnx from at runtime.
    # These are populated automatically at export time — do not copy files
    # manually, or you risk deploying a stale/wrong checkpoint (this has
    # already happened once).
    DEPLOYMENT_PATHS = {
        ('skin', 'dog'): r"D:\My Staff\Vet App\petscan_ai\backend\app\ml_models\skin\dogs\model.onnx",
        ('skin', 'cat'): r"D:\My Staff\Vet App\petscan_ai\backend\app\ml_models\skin\cats\model.onnx",
    }

    # ===== Task & Species =====
    TASK = 'skin'       # 'skin' or 'eye'
    SPECIES = 'dog'     # 'dog' or 'cat' (for eye, also supports 'both')

    # ===== Model Parameters =====
    IMAGE_SIZE = 224
    BATCH_SIZE = 32
    NUM_EPOCHS = 50
    LEARNING_RATE = 1e-4
    WEIGHT_DECAY = 1e-4
    NUM_WORKERS = 0
    PIN_MEMORY = True
    USE_AMP = True
    FREEZE_BACKBONE_EPOCHS = 5
    EARLY_STOPPING_PATIENCE = 10

    # ===== Device =====
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

    # ===== Class Names =====
    @classmethod
    def get_class_names(cls):
        if cls.TASK == 'skin':
            if cls.SPECIES == 'dog':
                return [
                    "Bacterial_dermatosis",
                    "Demodicosis",
                    "Dermatitis",
                    "Fungal_infections",
                    "Healthy",
                    "Hypersensitivity&Allergic_dermatitis",
                    "Ringworm"
                ]
            elif cls.SPECIES == 'cat':
                return [
                    "Flea_Allergy",
                    "Healthy",
                    "Ringworm",
                    "Scabies"
                ]
            else:
                raise ValueError("SPECIES must be 'dog' or 'cat' for skin task")

        elif cls.TASK == 'eye':
            if cls.SPECIES == 'dog':
                return [
                    "Conjunctivitis",
                    "Corneal_ulcer",
                    "Glaucoma",
                    "Cherry_eye",
                    "Cataract",
                    "Healthy"
                ]
            elif cls.SPECIES == 'cat':
                return [
                    "Conjunctivitis",
                    "Corneal_ulcer",
                    "Glaucoma",
                    "Cataract",
                    "Healthy"
                ]
            elif cls.SPECIES == 'both':
                return [
                    "Conjunctivitis",
                    "Corneal_ulcer",
                    "Glaucoma",
                    "Cherry_eye",
                    "Cataract",
                    "Healthy"
                ]
            else:
                raise ValueError("SPECIES must be 'dog', 'cat', or 'both' for eye task")
        else:
            raise ValueError("TASK must be 'skin' or 'eye'")

    @classmethod
    def get_display_names(cls):
        base = {
            # Skin
            "Bacterial_dermatosis": "Bacterial Dermatosis",
            "Demodicosis": "Demodicosis",
            "Dermatitis": "Dermatitis",
            "Fungal_infections": "Fungal Infections",
            "Healthy": "Healthy",
            "Hypersensitivity&Allergic_dermatitis": "Allergic Dermatitis",
            "Ringworm": "Ringworm",
            "Flea_Allergy": "Flea Allergy",
            "Scabies": "Scabies",
            # Eye
            "Conjunctivitis": "Conjunctivitis",
            "Corneal_ulcer": "Corneal Ulcer",
            "Glaucoma": "Glaucoma",
            "Cherry_eye": "Cherry Eye",
            "Cataract": "Cataract",
        }
        return {k: base[k] for k in cls.get_class_names() if k in base}

    @classmethod
    def get_species_folder(cls):
        return f"{cls.SPECIES}s_{cls.TASK}"  # e.g., "dogs_skin", "cats_eye"

    @classmethod
    def get_output_dir(cls):
        task_dir = os.path.join(cls.OUTPUT_DIR, cls.TASK)
        species_dir = os.path.join(task_dir, cls.SPECIES)
        os.makedirs(species_dir, exist_ok=True)
        return species_dir

    @classmethod
    def get_deployment_path(cls):
        key = (cls.TASK, cls.SPECIES)
        path = cls.DEPLOYMENT_PATHS.get(key)
        if path is None:
            raise ValueError(
                f"No deployment path configured for task={cls.TASK}, species={cls.SPECIES}. "
                f"Add an entry to Config.DEPLOYMENT_PATHS."
            )
        return path

    @classmethod
    def print_config(cls):
        print("=" * 60)
        print(f"  PetScan AI Training Config")
        print("=" * 60)
        print(f"Task:             {cls.TASK}")
        print(f"Species:          {cls.SPECIES}")
        print(f"Classes:          {len(cls.get_class_names())}")
        print(f"Device:           {cls.DEVICE}")
        if cls.DEVICE == "cuda":
            print(f"GPU:              {torch.cuda.get_device_name(0)}")
            print(f"VRAM:             {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
        print(f"Image Size:       {cls.IMAGE_SIZE}")
        print(f"Batch Size:       {cls.BATCH_SIZE}")
        print(f"Epochs:           {cls.NUM_EPOCHS}")
        print(f"Learning Rate:    {cls.LEARNING_RATE}")
        print(f"Weight Decay:     {cls.WEIGHT_DECAY}")
        print(f"Mixed Precision:  {cls.USE_AMP}")
        print(f"Freeze Epochs:    {cls.FREEZE_BACKBONE_EPOCHS}")
        print(f"Output Dir:       {cls.get_output_dir()}")
        print(f"Deployment Path:  {cls.get_deployment_path()}")
        print("=" * 60)

# ============================================================
# DATA LOADING
# ============================================================

class PetScanDataset(Dataset):
    """Task & Species-specific dataset."""

    def __init__(self, root_dir, transform=None, split='train', val_split=0.2):
        self.root_dir = Path(root_dir)
        self.transform = transform
        self.split = split
        self.species_folder = Config.get_species_folder()
        self.class_to_idx = {}
        self.idx_to_class = {}
        self.samples = []
        self.class_counts = {}

        self._load_dataset()
        self._split_dataset(val_split)

    def _normalize_class_name(self, name):
        """Normalize class name to match Config class names."""
        return name.replace(' ', '_')

    def _load_dataset(self):
        species_path = self.root_dir / self.species_folder
        if not species_path.exists():
            raise FileNotFoundError(f"Folder not found: {species_path}")

        class_folders = [d.name for d in species_path.iterdir() if d.is_dir()]
        if not class_folders:
            raise ValueError(f"No class folders found in {species_path}")

        class_folders_normalized = {self._normalize_class_name(f): f for f in class_folders}

        expected_classes = Config.get_class_names()
        for idx, class_name in enumerate(expected_classes):
            self.class_to_idx[class_name] = idx
            self.idx_to_class[idx] = class_name
            self.class_counts[class_name] = 0

        for folder_name, original_name in class_folders_normalized.items():
            if folder_name not in self.class_to_idx:
                print(f"⚠️ Warning: Class '{folder_name}' not in Config. Skipping.")
                continue
            class_dir = species_path / original_name
            images = list(class_dir.glob('*.jpg')) + list(class_dir.glob('*.jpeg')) + list(class_dir.glob('*.png'))
            for img_path in images:
                self.samples.append({
                    'path': str(img_path),
                    'class_name': folder_name,
                    'class_idx': self.class_to_idx[folder_name],
                })
                self.class_counts[folder_name] += 1

        print(f"📊 Loaded {len(self.samples)} images across {len(self.class_counts)} classes")
        print("Class distribution:")
        for class_name, count in self.class_counts.items():
            display = Config.get_display_names().get(class_name, class_name)
            print(f"  {display} ({class_name}): {count} images")

    def _split_dataset(self, val_split):
        class_samples = {}
        for sample in self.samples:
            class_idx = sample['class_idx']
            if class_idx not in class_samples:
                class_samples[class_idx] = []
            class_samples[class_idx].append(sample)

        self.train_samples = []
        self.val_samples = []

        for class_idx, samples in class_samples.items():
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
        image = Image.open(sample['path']).convert('RGB')
        if self.transform:
            image = self.transform(image)
        return {
            'image': image,
            'label': sample['class_idx'],
            'class_name': sample['class_name'],
            'path': sample['path']
        }

# ============================================================
# TRANSFORMS
# ============================================================

def get_transforms():
    train_transform = transforms.Compose([
        transforms.Resize((Config.IMAGE_SIZE, Config.IMAGE_SIZE)),
        transforms.RandomRotation(degrees=45),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.3),
        transforms.RandomAffine(degrees=0, translate=(0.2, 0.2), scale=(0.7, 1.3)),
        transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2, hue=0.1),
        transforms.RandomAutocontrast(p=0.3),
        transforms.RandomAdjustSharpness(sharpness_factor=2.0, p=0.3),
        transforms.RandomGrayscale(p=0.05),
        transforms.RandomPerspective(distortion_scale=0.2, p=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    val_transform = transforms.Compose([
        transforms.Resize((Config.IMAGE_SIZE, Config.IMAGE_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    return train_transform, val_transform

# ============================================================
# DATA LOADERS
# ============================================================

def create_data_loaders():
    train_transform, val_transform = get_transforms()

    train_dataset = PetScanDataset(
        root_dir=Config.DATA_ROOT,
        transform=train_transform,
        split='train',
        val_split=0.2
    )

    val_dataset = PetScanDataset(
        root_dir=Config.DATA_ROOT,
        transform=val_transform,
        split='val',
        val_split=0.2
    )

    print("\n🔍 Validation class distribution:")
    val_class_counts = {}
    for sample in val_dataset.samples:
        cls = sample['class_name']
        val_class_counts[cls] = val_class_counts.get(cls, 0) + 1
    for cls, count in sorted(val_class_counts.items()):
        display = Config.get_display_names().get(cls, cls)
        print(f"  {display}: {count} images")

    class_names = Config.get_class_names()
    class_counts = [train_dataset.class_counts.get(name, 0) for name in class_names]

    class_weights = 1.0 / (np.array(class_counts) + 1e-6)
    class_weights = class_weights / class_weights.sum() * len(class_counts)

    sample_weights = []
    for sample in train_dataset.samples:
        sample_weights.append(class_weights[sample['class_idx']])

    sampler = WeightedRandomSampler(
        weights=torch.tensor(sample_weights, dtype=torch.float),
        num_samples=len(train_dataset),
        replacement=True
    )

    train_loader = DataLoader(
    train_dataset,
    batch_size=Config.BATCH_SIZE,
    sampler=sampler,
    num_workers=Config.NUM_WORKERS,
    pin_memory=Config.PIN_MEMORY,
    prefetch_factor=2 if Config.NUM_WORKERS > 0 else None,
    persistent_workers=Config.NUM_WORKERS > 0
)

    val_loader = DataLoader(
        val_dataset,
        batch_size=Config.BATCH_SIZE * 2,
        shuffle=False,
        num_workers=Config.NUM_WORKERS,
        pin_memory=Config.PIN_MEMORY
    )

    print(f"\n✅ Data loaders created:")
    print(f"   Train: {len(train_dataset)} images")
    print(f"   Val:   {len(val_dataset)} images")
    print(f"   Classes: {len(class_names)}")

    return train_loader, val_loader, class_counts

# ============================================================
# MODEL
# ============================================================

class PetScanClassifier(nn.Module):
    def __init__(self, num_classes, backbone='efficientnet_b0'):
        super(PetScanClassifier, self).__init__()

        if backbone == 'efficientnet_b0':
            self.backbone = timm.create_model('efficientnet_b0', pretrained=True)
            self.feature_dim = self.backbone.num_features
            self.backbone.reset_classifier(0, '')
        elif backbone == 'resnet50':
            self.backbone = timm.create_model('resnet50', pretrained=True)
            self.feature_dim = self.backbone.num_features
            self.backbone.reset_classifier(0, '')
        else:
            raise ValueError(f"Unsupported backbone: {backbone}")

        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Dropout(0.5),
            nn.Linear(self.feature_dim, 512),
            nn.ReLU(),
            nn.Dropout(0.4),
            nn.Linear(512, num_classes)
        )

    def forward(self, x):
        features = self.backbone(x)
        return self.classifier(features)

# ============================================================
# LOSS
# ============================================================

class FocalLoss(nn.Module):
    def __init__(self, alpha=0.25, gamma=2.0, reduction='mean'):
        super(FocalLoss, self).__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.reduction = reduction

    def forward(self, inputs, targets):
        ce_loss = nn.functional.cross_entropy(inputs, targets, reduction='none')
        pt = torch.exp(-ce_loss)
        focal_loss = self.alpha * (1 - pt) ** self.gamma * ce_loss
        if self.reduction == 'mean':
            return focal_loss.mean()
        return focal_loss.sum()

class CombinedLoss(nn.Module):
    def __init__(self, num_classes, alpha=0.25, gamma=2.0, smoothing=0.1):
        super(CombinedLoss, self).__init__()
        self.num_classes = num_classes
        self.alpha = alpha
        self.gamma = gamma
        self.smoothing = smoothing

    def forward(self, inputs, targets):
        focal = FocalLoss(alpha=self.alpha, gamma=self.gamma)(inputs, targets)

        with torch.no_grad():
            true_dist = torch.zeros_like(inputs)
            true_dist.fill_(self.smoothing / (self.num_classes - 1))
            true_dist.scatter_(1, targets.unsqueeze(1), 1 - self.smoothing)

        log_probs = nn.functional.log_softmax(inputs, dim=1)
        smoothing_loss = -torch.sum(true_dist * log_probs, dim=1).mean()

        return 0.7 * focal + 0.3 * smoothing_loss

# ============================================================
# TRAINER
# ============================================================

class Trainer:
    def __init__(self, model, train_loader, val_loader):
        self.model = model.to(Config.DEVICE)
        self.train_loader = train_loader
        self.val_loader = val_loader

        num_classes = len(Config.get_class_names())
        self.criterion = CombinedLoss(
            num_classes=num_classes,
            alpha=0.25,
            gamma=2.0,
            smoothing=0.1
        )

        self.optimizer = optim.AdamW(
            self.model.parameters(),
            lr=Config.LEARNING_RATE,
            weight_decay=Config.WEIGHT_DECAY
        )

        self.scheduler = ReduceLROnPlateau(
            self.optimizer,
            mode='min',
            factor=0.5,
            patience=5,
            min_lr=1e-6
        )

        self.scaler = torch.cuda.amp.GradScaler() if Config.USE_AMP and Config.DEVICE == 'cuda' else None

        self.train_losses = []
        self.val_losses = []
        self.train_accs = []
        self.val_accs = []
        self.best_val_acc = 0.0
        self.best_val_loss = float('inf')
        self.best_model_state = None
        self.epochs_no_improve = 0
        self.output_dir = Config.get_output_dir()
        os.makedirs(self.output_dir, exist_ok=True)

        if Config.FREEZE_BACKBONE_EPOCHS > 0:
            self._freeze_backbone()

    def _freeze_backbone(self):
        for param in self.model.backbone.parameters():
            param.requires_grad = False
        print("🔒 Backbone frozen. Training only classifier head.")

    def _unfreeze_backbone(self):
        for param in self.model.backbone.parameters():
            param.requires_grad = True
        print("🔓 Backbone unfrozen. Fine-tuning full model.")

    def train_epoch(self, epoch):
        self.model.train()
        total_loss = 0
        correct = 0
        total = 0

        pbar = tqdm(self.train_loader, desc='Training')
        for batch in pbar:
            images = batch['image'].to(Config.DEVICE, non_blocking=True)
            labels = batch['label'].to(Config.DEVICE, non_blocking=True)

            self.optimizer.zero_grad()

            if self.scaler:
                with torch.cuda.amp.autocast():
                    outputs = self.model(images)
                    loss = self.criterion(outputs, labels)
                self.scaler.scale(loss).backward()
                self.scaler.step(self.optimizer)
                self.scaler.update()
            else:
                outputs = self.model(images)
                loss = self.criterion(outputs, labels)
                loss.backward()
                self.optimizer.step()

            total_loss += loss.item()
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()

            pbar.set_postfix({'loss': loss.item(), 'acc': 100. * correct / total})

        if epoch == Config.FREEZE_BACKBONE_EPOCHS:
            self._unfreeze_backbone()
            self.optimizer = optim.AdamW(
                self.model.parameters(),
                lr=Config.LEARNING_RATE * 0.1,
                weight_decay=Config.WEIGHT_DECAY
            )
            self.scheduler = ReduceLROnPlateau(
                self.optimizer,
                mode='min',
                factor=0.5,
                patience=5,
                min_lr=1e-6
            )

        return total_loss / len(self.train_loader), 100. * correct / total

    def validate(self):
        self.model.eval()
        total_loss = 0
        correct = 0
        total = 0
        all_preds = []
        all_labels = []
        all_classes = []

        with torch.no_grad():
            for batch in tqdm(self.val_loader, desc='Validating'):
                images = batch['image'].to(Config.DEVICE, non_blocking=True)
                labels = batch['label'].to(Config.DEVICE, non_blocking=True)
                outputs = self.model(images)
                loss = self.criterion(outputs, labels)
                total_loss += loss.item()
                _, predicted = outputs.max(1)
                total += labels.size(0)
                correct += predicted.eq(labels).sum().item()
                all_preds.extend(predicted.cpu().numpy())
                all_labels.extend(labels.cpu().numpy())
                all_classes.extend(batch['class_name'])

        return total_loss / len(self.val_loader), 100. * correct / total, all_preds, all_labels, all_classes

    def train(self):
        print(f"\n🚀 Starting training on {Config.DEVICE}")
        print(f"   Task: {Config.TASK}")
        print(f"   Species: {Config.SPECIES}")
        print(f"   Classes: {len(Config.get_class_names())}")
        print(f"   Epochs: {Config.NUM_EPOCHS}")
        print(f"   Batch size: {Config.BATCH_SIZE}")
        print("-" * 50)

        for epoch in range(1, Config.NUM_EPOCHS + 1):
            train_loss, train_acc = self.train_epoch(epoch)
            self.train_losses.append(train_loss)
            self.train_accs.append(train_acc)

            val_loss, val_acc, preds, labels, classes = self.validate()
            self.val_losses.append(val_loss)
            self.val_accs.append(val_acc)

            self.scheduler.step(val_loss)

            print(f"\n📊 Epoch {epoch}/{Config.NUM_EPOCHS}")
            print(f"   Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.2f}%")
            print(f"   Val Loss:   {val_loss:.4f} | Val Acc:   {val_acc:.2f}%")
            print(f"   LR: {self.optimizer.param_groups[0]['lr']:.6f}")

            if val_acc > self.best_val_acc:
                self.best_val_acc = val_acc
                self.best_val_loss = val_loss
                self.best_model_state = self.model.state_dict().copy()
                self.epochs_no_improve = 0

                torch.save({
                    'epoch': epoch,
                    'model_state_dict': self.model.state_dict(),
                    'optimizer_state_dict': self.optimizer.state_dict(),
                    'val_acc': val_acc,
                    'train_acc': train_acc,
                    'class_names': Config.get_class_names(),
                    'task': Config.TASK,
                    'species': Config.SPECIES,
                }, os.path.join(self.output_dir, 'best_model.pth'))
                print(f"   ✅ New best model saved! (Acc: {val_acc:.2f}%)")
            else:
                self.epochs_no_improve += 1
                print(f"   ⏳ No improvement for {self.epochs_no_improve} epochs")

            if self.epochs_no_improve >= Config.EARLY_STOPPING_PATIENCE:
                print(f"🛑 Early stopping triggered after {epoch} epochs.")
                break

        if self.best_model_state is not None:
            self.model.load_state_dict(self.best_model_state)

        print(f"\n🏆 Training complete! Best validation accuracy: {self.best_val_acc:.2f}%")
        self._save_model_info()
        return self.model

    def _save_model_info(self):
        info = {
            'task': Config.TASK,
            'species': Config.SPECIES,
            'best_val_acc': self.best_val_acc,
            'best_val_loss': self.best_val_loss,
            'num_classes': len(Config.get_class_names()),
            'class_names': Config.get_class_names(),
            'class_display_names': Config.get_display_names(),
            'train_losses': self.train_losses,
            'val_losses': self.val_losses,
            'train_accs': self.train_accs,
            'val_accs': self.val_accs,
            'config': {
                'image_size': Config.IMAGE_SIZE,
                'batch_size': Config.BATCH_SIZE,
                'learning_rate': Config.LEARNING_RATE,
                'weight_decay': Config.WEIGHT_DECAY,
                'num_epochs': Config.NUM_EPOCHS,
                'freeze_epochs': Config.FREEZE_BACKBONE_EPOCHS,
            }
        }
        with open(os.path.join(self.output_dir, 'model_info.json'), 'w') as f:
            json.dump(info, f, indent=2)
        self._plot_metrics()

    def _plot_metrics(self):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        ax1.plot(self.train_losses, label='Train Loss', color='#19A7A8')
        ax1.plot(self.val_losses, label='Val Loss', color='#F06A6A')
        ax1.set_xlabel('Epoch')
        ax1.set_ylabel('Loss')
        ax1.set_title('Training and Validation Loss')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2.plot(self.train_accs, label='Train Acc', color='#19A7A8')
        ax2.plot(self.val_accs, label='Val Acc', color='#F06A6A')
        ax2.axhline(y=self.best_val_acc, color='green', linestyle='--',
                   label=f'Best Val: {self.best_val_acc:.2f}%')
        ax2.set_xlabel('Epoch')
        ax2.set_ylabel('Accuracy (%)')
        ax2.set_title('Training and Validation Accuracy')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'training_metrics.png'), dpi=150)
        plt.close()
        print(f"📈 Training metrics saved to {self.output_dir}/training_metrics.png")

# ============================================================
# EVALUATION
# ============================================================

def evaluate_model(model, val_loader):
    model.eval()
    all_preds = []
    all_labels = []
    all_probs = []
    all_classes = []

    with torch.no_grad():
        for batch in tqdm(val_loader, desc='Evaluating'):
            images = batch['image'].to(Config.DEVICE)
            labels = batch['label']
            outputs = model(images)
            probs = torch.softmax(outputs, dim=1)
            _, preds = outputs.max(1)
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.numpy())
            all_probs.extend(probs.cpu().numpy())
            all_classes.extend(batch['class_name'])

    accuracy = accuracy_score(all_labels, all_preds) * 100
    class_names = Config.get_class_names()
    display_names = Config.get_display_names()
    report = classification_report(all_labels, all_preds, target_names=class_names, output_dict=True)
    cm = confusion_matrix(all_labels, all_preds)

    print(f"\n📊 Evaluation Results ({Config.TASK} - {Config.SPECIES} model):")
    print(f"   Accuracy: {accuracy:.2f}%")
    print(f"   Samples: {len(all_labels)}")

    print("\n📋 Per-class Performance:")
    for class_name in class_names:
        if class_name in report:
            display = display_names.get(class_name, class_name)
            print(f"   {display}:")
            print(f"      Precision: {report[class_name]['precision']:.3f}")
            print(f"      Recall:    {report[class_name]['recall']:.3f}")
            print(f"      F1-Score:  {report[class_name]['f1-score']:.3f}")

    _plot_confusion_matrix(cm, class_names, display_names)
    return accuracy, report, cm, all_preds, all_labels, all_probs

def _plot_confusion_matrix(cm, class_names, display_names):
    plt.figure(figsize=(12, 10))
    labels = [display_names.get(c, c) for c in class_names]
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=labels, yticklabels=labels,
                cbar_kws={'label': 'Count'})
    plt.title(f'Confusion Matrix - {Config.TASK.capitalize()} - {Config.SPECIES.capitalize()}')
    plt.xlabel('Predicted')
    plt.ylabel('True')
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(os.path.join(Config.get_output_dir(), 'confusion_matrix.png'), dpi=150)
    plt.close()

# ============================================================
# INFERENCE
# ============================================================

class PetScanInference:
    def __init__(self, model_path=None, task='skin', species='dog'):
        self.device = torch.device(Config.DEVICE)
        self.task = task
        self.species = species
        Config.TASK = task
        Config.SPECIES = species
        self.class_names = Config.get_class_names()
        self.display_names = Config.get_display_names()

        if model_path is None:
            model_path = os.path.join(Config.OUTPUT_DIR, task, species, 'best_model.pth')

        self.model = self._load_model(model_path)
        self.transform = transforms.Compose([
            transforms.Resize((Config.IMAGE_SIZE, Config.IMAGE_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def _load_model(self, model_path):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model not found: {model_path}")
        checkpoint = torch.load(model_path, map_location=self.device)
        model = PetScanClassifier(
            num_classes=len(self.class_names),
            backbone='efficientnet_b0'
        ).to(self.device)
        model.load_state_dict(checkpoint['model_state_dict'])
        model.eval()
        print(f"✅ Model loaded from {model_path}")
        print(f"   Task: {checkpoint.get('task', 'unknown')}")
        print(f"   Species: {checkpoint.get('species', 'unknown')}")
        print(f"   Val Acc: {checkpoint.get('val_acc', 'N/A')}%")
        return model

    def predict(self, image_path, return_probs=False):
        image = Image.open(image_path).convert('RGB')
        input_tensor = self.transform(image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            outputs = self.model(input_tensor)
            probs = torch.softmax(outputs, dim=1)
            _, predicted = outputs.max(1)

        class_idx = predicted.item()
        class_name = self.class_names[class_idx]
        confidence = probs[0][class_idx].item()

        top_probs, top_indices = torch.topk(probs, k=min(3, len(self.class_names)), dim=1)
        top_predictions = []
        for i in range(top_probs.size(1)):
            idx = top_indices[0][i].item()
            top_predictions.append({
                'class_name': self.class_names[idx],
                'class_display': self.display_names.get(self.class_names[idx], self.class_names[idx]),
                'confidence': top_probs[0][i].item()
            })

        result = {
            'predicted_class': class_name,
            'predicted_display': self.display_names.get(class_name, class_name),
            'confidence': confidence,
            'top_predictions': top_predictions
        }
        if return_probs:
            result['probabilities'] = probs[0].cpu().numpy()
        return result

# ============================================================
# ONNX EXPORT + DEPLOYMENT MANIFEST
# ============================================================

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
    print(f"   ✅ ONNX model saved to: {output_path}")


def write_deployment_manifest(output_path, val_acc, data_root):
    """
    Writes a small JSON file next to the deployed .onnx model recording
    what produced it. This exists purely so that the next time a result
    looks wrong, you can check 'what model is actually running and when
    was it trained' in one glance instead of guessing from file timestamps.
    """
    manifest_path = os.path.join(os.path.dirname(output_path), 'model_manifest.json')
    manifest = {
        'task': Config.TASK,
        'species': Config.SPECIES,
        'class_names': Config.get_class_names(),
        'trained_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'best_val_acc': val_acc,
        'source_data_root': str(data_root),
        'training_script': 'training.py',
        'image_size': Config.IMAGE_SIZE,
    }
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"   📝 Deployment manifest written to: {manifest_path}")

# ============================================================
# MAIN
# ============================================================

def main():
    print("\n🐾 " + "=" * 60)
    print("   PetScan AI - Unified Training")
    print("=" * 61)

    Config.print_config()

    species_folder = os.path.join(Config.DATA_ROOT, Config.get_species_folder())
    if not os.path.exists(species_folder):
        print(f"\n❌ Species folder not found: {species_folder}")
        print(f"   Expected: {Config.DATA_ROOT}/{Config.get_species_folder()}/")
        print("   Please organize your data and try again.")
        return

    # Fail fast on a missing deployment path BEFORE spending an hour training.
    deploy_path = Config.get_deployment_path()

    print("\n📂 Loading data...")
    train_loader, val_loader, class_counts = create_data_loaders()

    print("\n🏗️ Creating model...")
    num_classes = len(Config.get_class_names())
    model = PetScanClassifier(num_classes=num_classes, backbone='efficientnet_b0')
    print(f"   Model: EfficientNet-B0")
    print(f"   Parameters: {sum(p.numel() for p in model.parameters()):,}")

    trainer = Trainer(model, train_loader, val_loader)
    trained_model = trainer.train()

    print("\n📊 Evaluating best model...")
    best_model_path = os.path.join(Config.get_output_dir(), 'best_model.pth')
    inference = None
    if os.path.exists(best_model_path):
        inference = PetScanInference(best_model_path, task=Config.TASK, species=Config.SPECIES)
        evaluate_model(inference.model, val_loader)

    print("\n💾 Exporting model directly to deployment path...")
    print(f"   Target: {deploy_path}")
    try:
        export_model = inference.model if inference is not None else trained_model
        export_onnx(export_model, deploy_path)
        write_deployment_manifest(deploy_path, trainer.best_val_acc, Config.DATA_ROOT)
    except Exception as e:
        print(f"   ⚠️ ONNX export/deploy failed: {e}")
        print(f"   Model weights are still safe at: {best_model_path}")
        raise

    print("\n✅ Training complete!")
    print(f"   Checkpoint saved to: {best_model_path}")
    print(f"   Deployed ONNX model: {deploy_path}")
    print(f"   Metrics saved to: {Config.get_output_dir()}/model_info.json")
    print(f"   Training plots: {Config.get_output_dir()}/training_metrics.png")
    print(f"   Confusion matrix: {Config.get_output_dir()}/confusion_matrix.png")
    print("\n🐾 PetScan AI model ready!")


if __name__ == "__main__":
    main()