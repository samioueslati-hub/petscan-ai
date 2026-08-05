from fastapi import APIRouter

from app.api.v1.routes import auth, health, pets, predictions

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(pets.router, prefix="/pets", tags=["pets"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["predictions"])
