from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PetScan AI"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    secret_key: str = Field(min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    database_url: str
    cors_origins: list[str] = ["http://localhost:3000"]
    cors_origin_regex: str | None = None

    confidence_threshold: float = 0.65
    min_image_width: int = 224
    min_image_height: int = 224
    min_quality_score: float = 0.35

    storage_backend: str = "local"
    local_storage_path: str = "local_storage"
    s3_endpoint_url: str | None = None
    s3_bucket: str = "petscan-images"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None

    species_model_path: str | None = None
    body_part_model_path: str | None = None
    skin_onnx_model_path_dog: str = "app/ml_models/skin/dogs/model.onnx"
    skin_onnx_model_path_cat: str = "app/ml_models/skin/cats/model.onnx"
    eye_onnx_model_path: str = "app/ml_models/eye/model.onnx"


    refresh_token_expire_days: int = 30

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
