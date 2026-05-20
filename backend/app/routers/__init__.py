"""Routers module."""
from app.routers.reviews import router as reviews_router
from app.routers.health import router as health_router

__all__ = ["reviews_router", "health_router"]
