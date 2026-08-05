from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.services.ai_service import ModelRegistry

configure_logging()

app = FastAPI(
    title=settings.app_name,
    description="AI-powered pet health screening assistant. Not a veterinary diagnosis app.",
    version="0.1.0",
)


@app.on_event("startup")
def load_models() -> None:
    # Load all three ONNX models ONCE, at process startup, instead of on
    # every single /screen request. Reused for the lifetime of the process
    # via app.state + Depends(get_model_registry) in api/deps.py.
    app.state.model_registry = ModelRegistry()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router, prefix=settings.api_v1_prefix)

