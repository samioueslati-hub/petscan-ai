from uuid import UUID
from fastapi import UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.pet import Pet
from app.models.prediction import Prediction
from app.models.prediction_image import PredictionImage
from app.models.symptom import Symptom
from app.models.uploaded_image import UploadedImage
from app.models.user import User
from app.schemas.common import BodyArea, PredictionStatus, Species, Urgency
from app.schemas.prediction import PredictionResponse, SymptomInput
from app.services.ai_service import AIService
from app.services.image_quality_service import ImageQualityService
from app.services.recommendation_service import RecommendationService
from app.services.storage_service import StorageService


class PredictionService:
    async def create_prediction(
        self,
        user: User,
        images: list[UploadFile],
        selected_species: Species,
        selected_body_area: BodyArea,
        symptoms: list[SymptomInput],
        pet_id: UUID | None,
    ) -> PredictionResponse:
        if pet_id is not None:
            pet = self.db.get(Pet, pet_id)
            if pet is None or pet.owner_id != user.id:
                raise ValueError("Invalid pet_id")

        uploaded_records: list[tuple[UploadedImage, "ImageQualityResult", bytes]] = []

        for image in images:
            image_bytes = await image.read()
            quality = self.image_quality.inspect(image_bytes)
            storage_key = self.storage.save_image(
                image_bytes, str(user.id), image.filename, image.content_type or "application/octet-stream"
            )
            uploaded = UploadedImage(
                user_id=user.id,
                storage_key=storage_key,
                original_filename=image.filename,
                content_type=image.content_type or "application/octet-stream",
                size_bytes=len(image_bytes),
                width=quality.width,
                height=quality.height,
                quality_score=quality.quality_score,
            )
            self.db.add(uploaded)
            uploaded_records.append((uploaded, quality, image_bytes))

        self.db.flush()

        accepted_records = [r for r in uploaded_records if r[1].accepted]

        refusal_reason = None
        ai_result = None
        status = PredictionStatus.completed

        if not accepted_records:
            # None of the uploaded images passed quality checks.
            status = PredictionStatus.refused
            refusal_reason = uploaded_records[0][1].reason or "Uploaded images did not pass quality checks."
            urgency = self.recommendations.assess_urgency(selected_body_area, None, symptoms)
            best_bytes = None
        else:
            # Pick the highest-quality accepted image to feed the AI step.
            best_record = max(accepted_records, key=lambda r: r[1].quality_score)
            best_bytes = best_record[2]
            ai_result = self.ai.predict(best_bytes, selected_species, selected_body_area, symptoms)
            urgency = self.recommendations.assess_urgency(selected_body_area, ai_result.label, symptoms)
            if ai_result.uncertain:
                status = PredictionStatus.refused
                refusal_reason = "Prediction confidence is below the safety threshold."

        refused = status == PredictionStatus.refused

        # Note: we deliberately keep the label (and alternate_label, if any) even when
        # the result is refused for low confidence — the point is to say "possibly X or Y,
        # please see a vet," not to hide the model's guess entirely. A refusal with no
        # ai_result at all (e.g. no images passed quality checks) still has no label to show.
        label = ai_result.label if ai_result else None
        alternate_label = ai_result.alternate_label if ai_result else None
        confidence = ai_result.confidence if ai_result else None
        model_version = ai_result.model_version if ai_result else "quality-gate-v0.1"
        if refused and urgency == Urgency.low:
            urgency = Urgency.moderate

        recommendation = self.recommendations.recommendation_for(urgency, refused)
        prediction = Prediction(
            user_id=user.id,
            pet_id=pet_id,
            selected_species=selected_species.value,
            selected_body_area=selected_body_area.value,
            predicted_label=label,
            alternate_label=alternate_label,
            confidence=confidence,
            urgency=urgency.value,
            status=status.value,
            refusal_reason=refusal_reason,
            recommendation=recommendation,
            model_version=model_version,
        )
        self.db.add(prediction)
        self.db.flush()

        # Link every uploaded image to this prediction, marking the best one primary.
        best_id = None
        if accepted_records:
            best_id = max(accepted_records, key=lambda r: r[1].quality_score)[0].id

        for position, (uploaded, _quality, _bytes) in enumerate(uploaded_records):
            self.db.add(
                PredictionImage(
                    prediction_id=prediction.id,
                    image_id=uploaded.id,
                    position=position,
                    is_primary=(uploaded.id == best_id),
                )
            )

        for symptom in symptoms:
            self.db.add(Symptom(prediction_id=prediction.id, key=symptom.key, value=symptom.value))

        self.db.commit()
        self.db.refresh(prediction)

        return PredictionResponse(
            id=prediction.id,
            status=status,
            selected_species=selected_species,
            selected_body_area=selected_body_area,
            predicted_label=prediction.predicted_label,
            alternate_label=prediction.alternate_label,
            confidence=float(confidence) if confidence is not None else None,
            urgency=urgency,
            screening_message=self.recommendations.message_for(
                prediction.predicted_label, prediction.alternate_label, selected_body_area, refused
            ),
            recommendation=recommendation,
            refusal_reason=refusal_reason,
            model_version=model_version,
            created_at=prediction.created_at,
        )

    def clear_history(self, user: User, keep_for_training: bool) -> None:
        stmt = select(Prediction).where(Prediction.user_id == user.id, Prediction.archived_by_user == False)  # noqa: E712
        predictions = list(self.db.scalars(stmt))

        if keep_for_training:
            for prediction in predictions:
                prediction.archived_by_user = True
            self.db.commit()
            return

        for prediction in predictions:
            image_ids = [pi.image_id for pi in prediction.prediction_images]
            for image_id in image_ids:
                uploaded = self.db.get(UploadedImage, image_id)
                if uploaded is not None:
                    self.storage.delete_image(uploaded.storage_key)
                    self.db.delete(uploaded)
            self.db.delete(prediction)  # cascades to prediction_images and symptoms

        self.db.commit()

    def __init__(self, db: Session, ai: AIService | None = None) -> None:
        self.db = db
        self.image_quality = ImageQualityService()
        self.storage = StorageService()
        # Falls back to building a fresh AIService (and reloading all three
        # models) only if none is passed in — e.g. in tests/scripts that
        # construct PredictionService directly without going through the
        # FastAPI dependency graph. The real /screen route always passes
        # the shared, already-loaded instance below.
        self.ai = ai or AIService()
        self.recommendations = RecommendationService()