from app.schemas.common import BodyArea, Urgency
from app.schemas.prediction import SymptomInput

HIGH_RISK_TERMS = {
    "bleeding",
    "severe pain",
    "cannot open eye",
    "trauma",
    "chemical",
    "rapidly spreading",
    "lethargy",
    "not eating",
}

# Friendly display phrases for the real 7 skin classes the trained model outputs,
# plus legacy placeholder labels. Keys are lowercased; lookups lowercase the label first.
SKIN_CONDITION_DISPLAY = {
    "healthy": "no obvious skin concern",
    "healthy_skin": "no obvious skin concern",
    "bacterial_dermatosis": "a possible bacterial skin infection",
    "dermatitis_suspected": "skin inflammation",
    "dermatitis": "skin inflammation",
    "demodicosis": "possible demodectic mange",
    "fungal_infections": "a possible fungal skin infection",
    "hotspot": "possible hotspot",
    "hair_loss": "possible hair loss",
    "hypersensitivity": "a possible allergic skin reaction",
    "hypersensitivity&allergic_dermatitis": "a possible allergic skin reaction",
    "ringworm": "possible ringworm (a fungal infection)",
    "ringworm_suspected": "possible ringworm",
    "flea_allergy": "a possible flea allergy reaction",
    "scabies": "possible scabies (sarcoptic mange)",
}

# Real 4 eye classes from the trained ONNX model, plus legacy placeholder labels.
# Keys are lowercased; lookups lowercase the label first.
EYE_CONDITION_DISPLAY = {
    "healthy": "no obvious eye concern",
    "healthy_eye": "no obvious eye concern",
    "blepharitis": "possible blepharitis (eyelid inflammation)",
    "eyelid tumor": "a possible eyelid growth or tumor",
    "nuclear sclerosis": "possible nuclear sclerosis (lens haziness)",
    "red_eye": "possible eye redness",
    "eye_discharge": "possible eye discharge",
    "cloudy_eye": "a possible cloudy eye appearance",
    "swollen_eye": "possible eye swelling",
}

# Real eye classes that should always be treated as high urgency regardless of confidence.
EYE_HIGH_RISK_LABELS = {"eyelid tumor", "cloudy_eye", "swollen_eye"}


class RecommendationService:
    def assess_urgency(self, body_area: BodyArea, label: str | None, symptoms: list[SymptomInput]) -> Urgency:
        symptom_text = " ".join(item.value.lower() for item in symptoms)
        if any(term in symptom_text for term in HIGH_RISK_TERMS):
            return Urgency.high

        label_lower = label.lower() if label else None

        if body_area == BodyArea.eye and label_lower in EYE_HIGH_RISK_LABELS:
            return Urgency.high
        if label_lower and not label_lower.startswith("healthy"):
            return Urgency.moderate
        return Urgency.low

    def message_for(
        self,
        label: str | None,
        alternate_label: str | None,
        body_area: BodyArea,
        refused: bool,
    ) -> str:
        display_map = SKIN_CONDITION_DISPLAY if body_area == BodyArea.skin else EYE_CONDITION_DISPLAY

        if label is None:
            if refused:
                return "PetScan AI cannot provide a reliable screening result from this submission."
            return f"Possible {body_area.value} concern detected, but the screening label is unavailable."

        label_lower = label.lower()
        primary_display = display_map.get(label_lower, f"a possible {body_area.value} concern")

        # Ambiguous call: top-1 and top-2 predictions were close together.
        if alternate_label:
            alt_display = display_map.get(alternate_label.lower(), f"a possible {body_area.value} concern")
            return (
                f"This screening is uncertain between {primary_display} and {alt_display}. "
                "Please consult a veterinarian for an accurate diagnosis."
            )

        # Low confidence, no close second guess — still uncertain, just not a clean either/or.
        if refused:
            return (
                f"This screening suggests {primary_display}, but confidence is low. "
                "Please consult a veterinarian to confirm."
            )

        if label_lower in {"dermatitis", "dermatitis_suspected"}:
            return "Possible skin inflammation detected."
        if primary_display.startswith("skin inflammation"):
            return "Possible skin inflammation detected."
        if label_lower.startswith("healthy"):
            return f"{primary_display[0].upper()}{primary_display[1:]}."
        return f"{primary_display[0].upper()}{primary_display[1:]} detected."

    def recommendation_for(self, urgency: Urgency, refused: bool) -> str:
        if urgency == Urgency.high:
            return "High-risk signs were reported or detected. Please contact a veterinarian or emergency clinic as soon as possible."
        if refused:
            return "Try again with a clear, well-lit close-up photo. If symptoms are worsening or your pet seems unwell, contact a veterinarian."
        if urgency == Urgency.moderate:
            return "Monitor closely and book a veterinary appointment, especially if signs persist, spread, or your pet is uncomfortable."
        return "Continue monitoring. This screening is not a diagnosis; contact a veterinarian if signs change or you remain concerned."