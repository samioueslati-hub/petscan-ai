# PetScan AI

PetScan AI is an AI-powered pet health screening assistant for cats and dogs. It helps owners screen possible skin and eye concerns from smartphone photos and symptom questionnaires.

It is not a veterinary diagnosis app. All user-facing results must use cautious language such as "Possible skin inflammation detected" and must recommend veterinary care for urgent or uncertain cases.

## MVP Architecture

- Frontend: Flutter with Riverpod, GoRouter, Dio, image picker, secure token storage.
- Backend: Python FastAPI, modular clean architecture, JWT authentication.
- AI: PyTorch model abstraction with separate model slots for species, body-part, skin disease, and eye disease classifiers.
- Database: PostgreSQL via SQLAlchemy.
- Storage: S3-compatible key structure, with local development fallback.
- Deployment: Dockerized API, Postgres, and MinIO-compatible object storage.

## Structure

```text
petscan_ai/
  backend/          FastAPI service
  frontend/         Flutter application skeleton
  docs/             architecture, schema, roadmap
  docker-compose.yml
```

## Safety Principles

- Refuse low-quality images.
- Refuse uncertain predictions below the configured confidence threshold.
- Escalate urgency from questionnaire red flags.
- Never claim exact diagnosis.
- Show veterinary warnings for high-risk cases.

## Quick Start

```bash
cd petscan_ai
cp backend/.env.example backend/.env
docker compose up --build
```

API docs: `http://localhost:8000/docs`

Flutter:

```bash
cd frontend
flutter pub get
flutter run
```
## Backend Development Commands

Start services:

```bash
docker compose up -d
```

Rebuild only the API after backend code changes:

```bash
docker compose up -d --build api
```

Run database migrations manually:

```bash
docker compose exec api alembic upgrade head
```

Run backend tests:

```bash
docker compose run --rm api pytest -q
```

Run the live API smoke test:

```bash
docker compose exec api python scripts/smoke_test.py --base-url http://localhost:8000/api/v1
```

Stop services:

```bash
docker compose down
```

## AI Runtime Note

The MVP Docker image uses the placeholder AI pipeline and does not install PyTorch by default, which keeps local rebuilds fast. When real checkpoints are ready, install `backend/requirements-ml.txt` or build an ML-enabled image and set:

```bash
SPECIES_MODEL_PATH=
BODY_PART_MODEL_PATH=
SKIN_MODEL_PATH=
EYE_MODEL_PATH=
```

