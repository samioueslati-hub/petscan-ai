import io
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

from app.core.config import settings
from app.schemas.common import BodyArea, Species
from app.schemas.prediction import SymptomInput

logger = logging.getLogger(__name__)

# ============================================================
# Class name lists (must match the order used during training)
# ============================================================

SKIN_CLASS_NAMES_DOG = [
    "Bacterial_dermatosis",
    "Demodicosis",
    "Dermatitis",
    "Fungal_infections",
    "Healthy",
    "Hypersensitivity&Allergic_dermatitis",
    "Ringworm"
]

SKIN_CLASS_NAMES_CAT = [
    "Flea_Allergy",
    "Healthy",
    "Ringworm",
    "Scabies"
]

EYE_CLASS_NAMES = [
    "Blepharitis",
    "Eyelid Tumor",
    "Healthy",
    "Nuclear Sclerosis"
]

# Fallback placeholder labels (for when models are unavailable)
EYE_LABELS = ["healthy_eye", "red_eye", "eye_discharge", "cloudy_eye", "swollen_eye"]


# ============================================================
# Data classes
# ============================================================

@dataclass(frozen=True)
class AIResult:
    label: str
    confidence: float
    model_version: str
    uncertain: bool
    alternate_label: str | None = None


# ============================================================
# Model Registry (loads ONNX sessions)
# ============================================================

class ModelRegistry:
    def __init__(self) -> None:
        self.skin_onnx_dog = self._load_onnx(settings.skin_onnx_model_path_dog)
        self.skin_onnx_cat = self._load_onnx(settings.skin_onnx_model_path_cat)
        self.eye_onnx = self._load_onnx(settings.eye_onnx_model_path)

    def _load_onnx(self, path: str | None) -> ort.InferenceSession | None:
        if not path:
            return None
        if not Path(path).exists():
            logger.warning("ONNX model not found: %s", path)
            return None
        try:
            session = ort.InferenceSession(path, providers=['CPUExecutionProvider'])
            logger.info("Loaded ONNX model from %s", path)
            return session
        except Exception as e:
            logger.error("Failed to load ONNX model %s: %s", path, e)
            return None


# ============================================================
# AI Service
# ============================================================

class AIService:
    def __init__(self, registry: ModelRegistry | None = None) -> None:
        self.registry = registry or ModelRegistry()

    # ------------------------------------------------------------------
    # Preprocessing
    # ------------------------------------------------------------------

    def _preprocess_image(self, image_bytes: bytes) -> np.ndarray:
        """Convert image bytes to a normalized tensor (1,3,224,224) as numpy array."""
        image = Image.open(io.BytesIO(image_bytes))
        image = ImageOps.exif_transpose(image)  # correct orientation
        image = image.convert("RGB")
        image = image.resize((224, 224), Image.BILINEAR)

        # Same normalization torchvision's ToTensor + Normalize(imagenet mean/std) did:
        # scale to [0,1], then (x - mean) / std per channel.
        arr = np.asarray(image, dtype=np.float32) / 255.0  # (H, W, C)
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        arr = (arr - mean) / std

        arr = arr.transpose(2, 0, 1)          # (C, H, W)
        arr = np.expand_dims(arr, axis=0)     # (1, C, H, W)
        return arr.astype(np.float32)

    # ------------------------------------------------------------------
    # ONNX Inference
    # ------------------------------------------------------------------

    def _predict_onnx(
        self,
        session: ort.InferenceSession,
        image_bytes: bytes,
        class_names: list[str],
        model_version: str = "onnx-v1"
    ) -> AIResult:
        input_tensor = self._preprocess_image(image_bytes)
        inputs = {session.get_inputs()[0].name: input_tensor}
        outputs = session.run(None, inputs)
        logits = outputs[0]  # shape (1, num_classes)
        probs = np.exp(logits) / np.sum(np.exp(logits), axis=1, keepdims=True)
        top_idx = int(np.argmax(probs))
        top_conf = float(probs[0, top_idx])
        label = class_names[top_idx]
        uncertain = top_conf < settings.confidence_threshold
        return AIResult(
            label=label,
            confidence=top_conf,
            model_version=model_version,
            uncertain=uncertain,
            alternate_label=None
        )

    # ------------------------------------------------------------------
    # Main predict method
    # ------------------------------------------------------------------

    def predict(
        self,
        image_bytes: bytes,
        selected_species: Species,
        selected_body_area: BodyArea,
        symptoms: list[SymptomInput]
    ) -> AIResult:
        # ----- Skin -----
        if selected_body_area == BodyArea.skin:
            if selected_species == Species.dog and self.registry.skin_onnx_dog is not None:
                return self._predict_onnx(
                    self.registry.skin_onnx_dog,
                    image_bytes,
                    SKIN_CLASS_NAMES_DOG,
                    model_version="skin-dog-onnx-v1"
                )
            elif selected_species == Species.cat and self.registry.skin_onnx_cat is not None:
                return self._predict_onnx(
                    self.registry.skin_onnx_cat,
                    image_bytes,
                    SKIN_CLASS_NAMES_CAT,
                    model_version="skin-cat-onnx-v1"
                )
            else:
                # Fallback to symptom-based placeholder
                logger.warning("Skin model for %s unavailable; falling back to placeholder", selected_species)
                symptom_map = {item.key.lower(): item.value.lower() for item in symptoms}
                label = self._skin_label_from_symptoms(symptom_map)
                labels = ["healthy_skin", "dermatitis_suspected", "ringworm_suspected", "hotspot", "hair_loss"]
                confidence = self._placeholder_confidence(label, labels, symptom_map)
                return AIResult(
                    label=label,
                    confidence=confidence,
                    model_version="mvp-placeholder-v0.1",
                    uncertain=confidence < settings.confidence_threshold
                )

        # ----- Eye -----
        elif selected_body_area == BodyArea.eye:
            if self.registry.eye_onnx is not None:
                return self._predict_onnx(
                    self.registry.eye_onnx,
                    image_bytes,
                    EYE_CLASS_NAMES,
                    model_version="eye-onnx-v1"
                )
            else:
                # Fallback to symptom-based placeholder
                logger.warning("Eye ONNX model unavailable; falling back to placeholder")
                symptom_map = {item.key.lower(): item.value.lower() for item in symptoms}
                label = self._eye_label_from_symptoms(symptom_map)
                labels = EYE_LABELS
                confidence = self._placeholder_confidence(label, labels, symptom_map)
                return AIResult(
                    label=label,
                    confidence=confidence,
                    model_version="mvp-placeholder-v0.1",
                    uncertain=confidence < settings.confidence_threshold
                )

        else:
            raise ValueError(f"Unsupported body area: {selected_body_area}")

    # ------------------------------------------------------------------
    # Symptom-based placeholder logic (fallback)
    # ------------------------------------------------------------------

    def _skin_label_from_symptoms(self, symptoms: dict[str, str]) -> str:
        text = " ".join(symptoms.values())
        if "hair" in text or "bald" in text or "loss" in text:
            return "hair_loss"
        if "circle" in text or "ring" in text or "scaly" in text:
            return "ringworm_suspected"
        if "hot" in text or "wet" in text or "oozing" in text:
            return "hotspot"
        if "itch" in text or "red" in text or "rash" in text:
            return "dermatitis_suspected"
        return "healthy_skin"

    def _eye_label_from_symptoms(self, symptoms: dict[str, str]) -> str:
        text = " ".join(symptoms.values())
        if "cloud" in text or "opaque" in text or "blue" in text:
            return "cloudy_eye"
        if "swollen" in text or "puffy" in text:
            return "swollen_eye"
        if "discharge" in text or "pus" in text or "tears" in text:
            return "eye_discharge"
        if "red" in text or "bloodshot" in text:
            return "red_eye"
        return "healthy_eye"

    def _placeholder_confidence(self, label: str, labels: list[str], symptoms: dict[str, str]) -> float:
        if label.startswith("healthy") and symptoms:
            return 0.58
        if label in labels and symptoms:
            return 0.72
        return 0.62