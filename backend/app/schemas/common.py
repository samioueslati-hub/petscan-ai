from enum import StrEnum


class Species(StrEnum):
    cat = "cat"
    dog = "dog"


class BodyArea(StrEnum):
    skin = "skin"
    eye = "eye"


class Urgency(StrEnum):
    low = "low"
    moderate = "moderate"
    high = "high"


class PredictionStatus(StrEnum):
    completed = "completed"
    refused = "refused"
