"""
RenoveJá+ - Routers Package
Todos os routers da API
"""

from .auth import router as auth_router
from .profile import router as profile_router
from .requests import router as requests_router
from .payments import router as payments_router
from .doctors import router as doctors_router
from .nursing import router as nursing_router
from .chat import router as chat_router
from .notifications import router as notifications_router
from .admin import router as admin_router
from .video import router as video_router
from .health import router as health_router
from .queue import router as queue_router
from .ai import router as ai_router
from .reviews import router as reviews_router
from .webhooks import router as webhooks_router

__all__ = [
    'auth_router',
    'profile_router',
    'requests_router',
    'payments_router',
    'doctors_router',
    'nursing_router',
    'chat_router',
    'notifications_router',
    'admin_router',
    'video_router',
    'health_router',
    'queue_router',
    'ai_router',
    'reviews_router',
    'webhooks_router',
]
