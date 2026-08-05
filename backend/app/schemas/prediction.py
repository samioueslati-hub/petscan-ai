from datetime import datetime
from uuid import UUID
from pydantic import BaseModel

from app.schemas.common import BodyArea, PredictionStatus, Species, Urgency


class SymptomInput(BaseModel):
    key: str
    value: str


class PredictionResponse(BaseModel):
    id: UUID
    status: PredictionStatus
    selected_species: Species
    selected_body_area: BodyArea
    predicted_label: str | None
    alternate_label: str | None
    confidence: float | None
    urgency: Urgency
    screening_message: str
    recommendation: str
    refusal_reason: str | None
    model_version: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PredictionHistoryItem(BaseModel):
    id: UUID
    pet_id: UUID | None
    pet_name: str | None
    selected_species: Species
    selected_body_area: BodyArea
    predicted_label: str | None
    alternate_label: str | None
    confidence: float | None
    urgency: Urgency
    status: PredictionStatus
    created_at: datetime

    model_config = {"from_attributes": True}