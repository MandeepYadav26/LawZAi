"""FastAPI route package exports."""

from .auth_routes import router as auth_router
from .chat_routes import router as chat_router
from .law_routes import router as law_router
from .traffic_routes import router as traffic_router

__all__ = ["auth_router", "chat_router", "law_router", "traffic_router"]
