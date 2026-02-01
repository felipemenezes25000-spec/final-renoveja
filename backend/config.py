"""
RenoveJá+ - Configuração Centralizada
Todas as configurações do sistema em um único lugar
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carregar .env
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env', encoding='utf-8')

# ============== AMBIENTE ==============
ENVIRONMENT = os.getenv("ENVIRONMENT", os.getenv("ENV", "development"))
IS_PRODUCTION = ENVIRONMENT == "production"
IS_DEVELOPMENT = ENVIRONMENT == "development"
IS_STAGING = ENVIRONMENT == "staging"

# ============== API ==============
API_URL = os.getenv("API_URL", "http://localhost:8001")
API_VERSION = "2.0.0"

# ============== SEGURANÇA ==============
TOKEN_EXPIRATION_HOURS = int(os.getenv("TOKEN_EXPIRATION_HOURS", "24"))
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

# ============== SUPABASE ==============
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

# ============== MERCADO PAGO ==============
MERCADOPAGO_ACCESS_TOKEN = os.getenv("MERCADOPAGO_ACCESS_TOKEN", "")
MERCADOPAGO_PUBLIC_KEY = os.getenv("MERCADOPAGO_PUBLIC_KEY", "")
MERCADOPAGO_WEBHOOK_SECRET = os.getenv("MERCADOPAGO_WEBHOOK_SECRET", "")
MERCADOPAGO_ENABLED = bool(MERCADOPAGO_ACCESS_TOKEN)

# ============== VIDEO ==============
DAILY_API_KEY = os.getenv("DAILY_API_KEY", "")
JITSI_SERVER = os.getenv("JITSI_SERVER", "meet.jit.si")
AGORA_APP_ID = os.getenv("AGORA_APP_ID", "")
AGORA_APP_CERTIFICATE = os.getenv("AGORA_APP_CERTIFICATE", "")

# ============== OPENAI ==============
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_ENABLED = bool(OPENAI_API_KEY)

# ============== EMAIL ==============
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "noreply@renoveja.com.br")

# ============== MONITORAMENTO ==============
SENTRY_DSN = os.getenv("SENTRY_DSN", "")
RELEASE_VERSION = os.getenv("RELEASE_VERSION", "1.0.0")

# ============== CORS ==============
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8081").split(",")]
if IS_PRODUCTION:
    ALLOWED_ORIGINS.extend([
        "https://app.renoveja.com.br",
        "https://renoveja.com.br",
        "https://admin.renoveja.com.br"
    ])

# ============== PREÇOS ==============
PRESCRIPTION_PRICES = {
    "simple": 39.90,
    "controlled": 59.90,
    "blue": 79.90
}

EXAM_PRICES = {
    "laboratory": 29.90,
    "imaging": 49.90,
    "specialized": 69.90
}

CONSULTATION_BASE_PRICE = 59.90

DURATION_MULTIPLIERS = {
    15: 0.6,
    30: 1.0,
    45: 1.4,
    60: 1.8
}

# ============== VALIDAÇÃO ==============
VALID_BRAZILIAN_STATES = [
    'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA',
    'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN',
    'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'
]

# ============== STARTUP VALIDATION ==============
def validate_config():
    """Validar configurações críticas no startup"""
    errors = []
    
    if IS_PRODUCTION:
        if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
            errors.append("ERRO CRITICO: Supabase obrigatorio em producao!")
        if SECRET_KEY == "dev-secret-key-change-in-production":
            errors.append("ERRO CRÍTICO: SECRET_KEY padrão em produção!")
        if not SENTRY_DSN:
            print("⚠️  AVISO: Sentry não configurado em produção")
    
    if errors:
        for error in errors:
            print(f"❌ {error}")
        if IS_PRODUCTION:
            raise RuntimeError("Configuração inválida para produção. Corrija os erros acima.")
    
    # Log de configuração (sem emojis para evitar UnicodeEncodeError no Windows)
    print(f"Ambiente: {ENVIRONMENT}")
    print(f"Banco: Supabase")
    print(f"MercadoPago: {'Configurado' if MERCADOPAGO_ENABLED else 'Simulado'}")
    print(f"OpenAI: {'Configurado' if OPENAI_ENABLED else 'Desabilitado'}")
