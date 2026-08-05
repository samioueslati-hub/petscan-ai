# Development Roadmap

## Phase 1: MVP Foundation

- JWT auth, registration, login, and `me`.
- Image upload, quality checks, local storage fallback, and S3-compatible keys.
- Prediction endpoint with PyTorch placeholders and safety refusals.
- Prediction history.
- Flutter auth, upload, questionnaire, result, and history flows.

## Phase 2: Model Readiness

- Curate veterinary-reviewed datasets.
- Split train/validation/test by pet and source.
- Add calibration, threshold tuning, and false-negative analysis.
- Add model cards and versioned checkpoint registry.
- Add human review queue for uncertain and high-risk cases.

## Phase 3: Clinical Safety

- Veterinary advisory review of wording and triage rules.
- Emergency warning flows for eye trauma, severe swelling, bleeding, pain, and rapid spread.
- Audit logging and consent management.
- Regional veterinary resource links.

## Phase 4: Cloud Deployment

- Alembic migrations.
- CI checks, tests, container scanning, and release tags.
- Managed Postgres and object storage.
- Metrics, traces, structured logs, and alerting.
