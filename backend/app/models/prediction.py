from datetime import datetime
from uuid import UUID as PyUUID, uuid4
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[PyUUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[PyUUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    pet_id: Mapped[PyUUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("pets.id"))
    selected_species: Mapped[str] = mapped_column(String(16), nullable=False)
    selected_body_area: Mapped[str] = mapped_column(String(16), nullable=False)
    predicted_label: Mapped[str | None] = mapped_column(String(80))
    alternate_label: Mapped[str | None] = mapped_column(String(80))
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))
    urgency: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    refusal_reason: Mapped[str | None] = mapped_column(Text)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    archived_by_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    @property
    def pet_name(self) -> str | None:
        return self.pet.name if self.pet else None

    user = relationship("User", back_populates="predictions")
    pet = relationship("Pet", back_populates="predictions")
    prediction_images = relationship(
        "PredictionImage", back_populates="prediction", cascade="all, delete-orphan", order_by="PredictionImage.position"
    )
    symptoms = relationship("Symptom", back_populates="prediction", cascade="all, delete-orphan")