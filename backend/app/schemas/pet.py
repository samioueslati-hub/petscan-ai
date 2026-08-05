from uuid import UUID
from pydantic import BaseModel, Field

from app.schemas.common import Species


class PetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    species: Species
    breed: str | None = Field(default=None, max_length=120)
    age_years: float | None = Field(default=None, ge=0, le=40)


class PetRead(PetCreate):
    id: UUID

    model_config = {"from_attributes": True}
