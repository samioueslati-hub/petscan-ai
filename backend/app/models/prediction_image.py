from uuid import UUID as PyUUID, uuid4
from sqlalchemy import ForeignKey, Integer, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PredictionImage(Base):
    __tablename__ = "prediction_images"

    id: Mapped[PyUUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    prediction_id: Mapped[PyUUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("predictions.id"), nullable=False
    )
    image_id: Mapped[PyUUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("uploaded_images.id"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_primary: Mapped[bool] = mapped_column(default=False)

    prediction = relationship("Prediction", back_populates="prediction_images")
    image = relationship("UploadedImage")