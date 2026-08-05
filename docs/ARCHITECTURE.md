# PetScan AI Architecture

## Product Positioning

PetScan AI is an AI-powered pet health screening assistant. It screens user-submitted photos and questionnaire answers for possible skin or eye concerns in cats and dogs. It does not diagnose disease.

## Request Flow

1. User authenticates with JWT.
2. User uploads an image and selects species and body area.
3. API validates file type, dimensions, sharpness, and basic quality.
4. Image is stored with an S3-compatible object key.
5. AI service runs the model pipeline:
   - Species classifier
   - Body-part classifier
   - Skin disease classifier or eye disease classifier
6. Prediction service combines model confidence with symptom red flags.
7. Low-quality or uncertain results are refused.
8. API returns cautious screening language, confidence, urgency, recommendations, and warnings.
9. Prediction history is persisted for the user.

## Backend Layers

- `api`: HTTP routes and request validation.
- `core`: settings, security, logging.
- `db`: database engine and session lifecycle.
- `models`: SQLAlchemy persistence models.
- `schemas`: Pydantic DTOs.
- `services`: auth, image quality, storage, AI, prediction orchestration, recommendations.

## AI Upgrade Strategy

`AIService` exposes a stable `predict()` interface. Model loading is isolated behind `ModelRegistry`, so future PyTorch checkpoints, ONNX exports, ensembles, or remote inference providers can be added without changing API routes.

## Safety Gates

- Quality gate before inference.
- Confidence threshold after inference.
- Red-flag symptom escalation.
- Cautious labels and recommendations.
- Persisted refusal reasons for auditability.
