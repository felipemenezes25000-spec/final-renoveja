"""
RenoveJá+ - Health Router
Endpoints de saúde da API e status de integrações
"""

from fastapi import APIRouter
from datetime import datetime

from config import (
    ENVIRONMENT, API_VERSION,
    MERCADOPAGO_ENABLED, OPENAI_ENABLED,
    DAILY_API_KEY, SENTRY_DSN
)

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Health check da API"""
    return {
        "status": "healthy",
        "version": API_VERSION,
        "environment": ENVIRONMENT,
        "database": "supabase",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/integrations/status")
async def integrations_status():
    """Status das integrações externas"""
    return {
        "supabase": {
            "enabled": True,
            "status": "connected"
        },
        "mercadopago": {
            "enabled": MERCADOPAGO_ENABLED,
            "status": "configured" if MERCADOPAGO_ENABLED else "simulated"
        },
        "openai": {
            "enabled": OPENAI_ENABLED,
            "status": "configured" if OPENAI_ENABLED else "disabled"
        },
        "video": {
            "provider": "daily" if DAILY_API_KEY else "jitsi",
            "status": "configured"
        },
        "monitoring": {
            "sentry": bool(SENTRY_DSN),
            "status": "configured" if SENTRY_DSN else "disabled"
        }
    }


@router.get("/specialties")
async def get_specialties():
    """Listar especialidades disponíveis"""
    return {
        "specialties": [
            {"id": "general", "name": "Clínico Geral", "available": True},
            {"id": "cardiology", "name": "Cardiologia", "available": False},
            {"id": "dermatology", "name": "Dermatologia", "available": False},
            {"id": "gynecology", "name": "Ginecologia", "available": False},
            {"id": "orthopedics", "name": "Ortopedia", "available": False},
            {"id": "psychiatry", "name": "Psiquiatria", "available": False},
            {"id": "nutrition", "name": "Nutrição", "available": False},
            {"id": "endocrinology", "name": "Endocrinologia", "available": False},
        ]
    }
