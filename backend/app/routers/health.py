"""Health check route."""
from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.review import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Check API health status."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        llm_configured=bool(settings.OPENAI_API_KEY),
        mock_mode=not settings.OPENAI_API_KEY or settings.USE_MOCK_REVIEWER,
    )
