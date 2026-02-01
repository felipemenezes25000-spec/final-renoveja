"""
RenoveJá+ - Funções Helper Gerais
Utilitários diversos usados em todo o sistema
"""

import uuid
from datetime import datetime
from config import (
    PRESCRIPTION_PRICES, 
    EXAM_PRICES, 
    CONSULTATION_BASE_PRICE,
    DURATION_MULTIPLIERS
)


def generate_uuid() -> str:
    """Generate a new UUID string"""
    return str(uuid.uuid4())


def now_iso() -> str:
    """Get current UTC datetime as ISO string"""
    return datetime.utcnow().isoformat()


def serialize_datetime(obj):
    """Convert datetime objects to ISO format strings"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    return obj


def get_prescription_price(prescription_type: str) -> float:
    """Get price for prescription type"""
    return PRESCRIPTION_PRICES.get(prescription_type, 49.90)


def get_exam_price(exam_type: str) -> float:
    """Get price for exam type"""
    return EXAM_PRICES.get(exam_type, 39.90)


def calculate_consultation_price(specialty: str, duration: int) -> float:
    """Calculate consultation price based on specialty and duration"""
    base_price = CONSULTATION_BASE_PRICE
    multiplier = DURATION_MULTIPLIERS.get(duration, 1.0)
    return round(base_price * multiplier, 2)


def get_price(request_type: str, subtype: str = None) -> float:
    """Get price for any request type"""
    if request_type == "prescription":
        return get_prescription_price(subtype or "simple")
    elif request_type == "exam":
        return get_exam_price(subtype or "laboratory")
    elif request_type == "consultation":
        return CONSULTATION_BASE_PRICE
    return 49.90


def generate_pix_code() -> str:
    """Generate a simulated PIX code"""
    return f"00020126580014BR.GOV.BCB.PIX0136{str(uuid.uuid4())}5204000053039865802BR5925RENOVEJA TELEMEDICINA6009SAO PAULO62070503***6304"


def format_currency(value: float) -> str:
    """Format value as Brazilian currency"""
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mask_cpf(cpf: str) -> str:
    """Mask CPF for display (XXX.XXX.XXX-XX -> XXX.***.***-XX)"""
    if not cpf or len(cpf) < 11:
        return cpf
    clean = cpf.replace(".", "").replace("-", "")
    return f"{clean[:3]}.***.***.{clean[-2:]}"


def mask_email(email: str) -> str:
    """Mask email for display (user@domain.com -> u***@domain.com)"""
    if not email or "@" not in email:
        return email
    local, domain = email.split("@")
    if len(local) <= 2:
        return f"{local[0]}***@{domain}"
    return f"{local[0]}***{local[-1]}@{domain}"


def truncate_string(text: str, max_length: int = 100) -> str:
    """Truncate string with ellipsis"""
    if not text or len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."
