import json
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.common import BodyArea, Species
from app.schemas.prediction import PredictionHistoryItem, PredictionResponse, SymptomInput
from app.services.prediction_service import PredictionService
from app.services.ai_service import AIService
from app.api.deps import get_ai_service

router = APIRouter()


def parse_optional_pet_id(value: str | None) -> UUID | None:
    if value is None or not value.strip():
        return None
    try:
        return UUID(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="pet_id must be a valid UUID or left blank") from exc


def parse_symptoms_json(value: str | None) -> list[SymptomInput]:
    if value is None or not value.strip():
        return []
    try:
        raw_symptoms = json.loads(value)
        if not isinstance(raw_symptoms, list):
            raise ValueError("symptoms_json must be a JSON list")
        return [SymptomInput(**item) for item in raw_symptoms]
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Invalid symptoms_json") from exc


@router.post("/screen", response_model=PredictionResponse)
async def screen_pet_health(
    species: Species = Form(...),
    body_area: BodyArea = Form(...),
    symptoms_json: str | None = Form(default=None),
    pet_id: str | None = Form(default=None),
    images: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    ai_service: AIService = Depends(get_ai_service),
) -> PredictionResponse:
    if not (1 <= len(images) <= 5):
        raise HTTPException(status_code=422, detail="Upload between 1 and 5 photos for best accuracy.")
    symptoms = parse_symptoms_json(symptoms_json)
    normalized_pet_id = parse_optional_pet_id(pet_id)

    service = PredictionService(db, ai=ai_service)
    try:
        return await service.create_prediction(current_user, images, species, body_area, symptoms, normalized_pet_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/history", response_model=list[PredictionHistoryItem])
def prediction_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Prediction]:
    stmt = (
        select(Prediction)
        .where(Prediction.user_id == current_user.id, Prediction.archived_by_user == False)  # noqa: E712
        .order_by(desc(Prediction.created_at))
        .limit(50)
    )
    return list(db.scalars(stmt))

from pydantic import BaseModel


class ClearHistoryRequest(BaseModel):
    keep_for_training: bool = False


@router.delete("/history", status_code=204)
def clear_history(
    payload: ClearHistoryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    service = PredictionService(db)
    service.clear_history(current_user, keep_for_training=payload.keep_for_training)
