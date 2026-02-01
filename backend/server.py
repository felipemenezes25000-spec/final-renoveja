"""
RenoveJá+ API - FastAPI Backend
Versão modularizada com Supabase/PostgreSQL
"""

import logging
from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pathlib import Path

# Import config
from config import (
    ENVIRONMENT, IS_PRODUCTION, IS_DEVELOPMENT,
    ALLOWED_ORIGINS, API_VERSION, validate_config
)
from database import DatabaseError

# Import monitoring
from monitoring import init_sentry

# Import all routers
from routers import (
    auth_router,
    profile_router,
    requests_router,
    payments_router,
    doctors_router,
    nursing_router,
    chat_router,
    notifications_router,
    admin_router,
    video_router,
    queue_router,
    health_router,
    ai_router,
)

# ============== STARTUP ==============

# Validate configuration
validate_config()

# Initialize Sentry monitoring
init_sentry()

# Rate limiter - usa .env.ratelimit (ASCII) para evitar UnicodeDecodeError no Windows
ROOT_DIR = Path(__file__).parent
limiter = Limiter(key_func=get_remote_address, config_filename=str(ROOT_DIR / ".env.ratelimit"))

# ============== APP SETUP ==============

OPENAPI_DESCRIPTION = """
## RenoveJá+ API – Telemedicina

API REST do backend RenoveJá+, com autenticação JWT, pedidos de consulta, 
prescrição, exames, chat, pagamentos (Mercado Pago) e integrações.

### Documentação
- **Swagger UI:** [GET /docs](/docs)
- **ReDoc:** [GET /redoc](/redoc)
- **OpenAPI JSON:** [GET /openapi.json](/openapi.json)
"""

app = FastAPI(
    title="RenoveJá+ API",
    version=API_VERSION,
    description=OPENAPI_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=[
        {"name": "Health", "description": "Status da API"},
        {"name": "Auth", "description": "Registro, login e sessão"},
        {"name": "Perfil", "description": "Perfil do usuário e push token"},
        {"name": "Pedidos", "description": "Prescrição, exame e consulta"},
        {"name": "Médicos", "description": "Fila e disponibilidade de médicos"},
        {"name": "Enfermagem", "description": "Fila e ações de enfermagem"},
        {"name": "Pagamentos", "description": "PIX e webhooks Mercado Pago"},
        {"name": "Chat", "description": "Mensagens por pedido"},
        {"name": "Notificações", "description": "Notificações do usuário"},
        {"name": "Fila", "description": "Estatísticas e atribuição de pedidos"},
        {"name": "Vídeo", "description": "Salas de vídeo e consulta"},
        {"name": "IA", "description": "Análise de documentos"},
        {"name": "Admin", "description": "Estatísticas e gestão"},
    ],
)

# Rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# Database error handler - retorna 503 com mensagem amigavel
@app.exception_handler(DatabaseError)
async def database_error_handler(request, exc: DatabaseError):
    from starlette.responses import JSONResponse
    status = exc.status_code if exc.status_code and 400 <= exc.status_code < 600 else 503
    detail = exc.message
    if IS_DEVELOPMENT and exc.detail:
        detail = f"{exc.message} | {exc.detail}"
    return JSONResponse(
        status_code=status,
        content={"detail": detail},
    )

# ============== OPENAPI (schema estatico) ==============
import json
_OPENAPI_JSON_PATH = (ROOT_DIR / "openapi.json").resolve()
_orig_openapi = app.openapi
app.openapi = lambda: json.load(open(_OPENAPI_JSON_PATH, encoding="utf-8")) if _OPENAPI_JSON_PATH.exists() else _orig_openapi()

# ============== ROOT ROUTE ==============

@app.get("/", tags=["Health"])
async def root():
    """Página inicial da API"""
    return {
        "app": "🏥 RenoveJá+ API",
        "version": API_VERSION,
        "status": "online",
        "environment": ENVIRONMENT,
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "health": "/api/health",
        "message": "Bem-vindo à API do RenoveJá!"
    }

# ============== REGISTER ROUTERS ==============

api_router = APIRouter(prefix="/api")

# Auth & Profile
api_router.include_router(auth_router)
api_router.include_router(profile_router)

# Core business
api_router.include_router(requests_router)
api_router.include_router(payments_router)
api_router.include_router(doctors_router)
api_router.include_router(nursing_router)

# Communication
api_router.include_router(chat_router)
api_router.include_router(notifications_router)

# Features
api_router.include_router(video_router)
api_router.include_router(queue_router)
api_router.include_router(ai_router)

# Admin & Health
api_router.include_router(admin_router)
api_router.include_router(health_router)

# Include main router
app.include_router(api_router)

# ============== CORS ==============

_cors_kw = dict(
    allow_credentials=True,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-CSRF-Token"],
    expose_headers=["X-Total-Count", "X-Request-ID"],
    max_age=3600,
)

# In development, allow any origin (for Expo Go on mobile)
if IS_DEVELOPMENT:
    _cors_kw["allow_origin_regex"] = r".*"

app.add_middleware(CORSMiddleware, **_cors_kw)

# ============== LOGGING ==============

logging.basicConfig(
    level=logging.DEBUG if IS_DEVELOPMENT else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info(f"🚀 RenoveJá+ API v{API_VERSION} started")
logger.info(f"📍 Environment: {ENVIRONMENT}")

# ============== MAIN ==============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8001,
        reload=IS_DEVELOPMENT
    )
