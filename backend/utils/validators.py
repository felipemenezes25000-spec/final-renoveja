"""
RenoveJá+ - Funções de Validação
Validações de CPF, CRM, COREN, senha, imagens, etc.
"""

import re
import base64
from config import VALID_BRAZILIAN_STATES


def validate_cpf(cpf: str) -> bool:
    """Validate CPF using the official algorithm"""
    if not cpf:
        return True  # CPF is optional
    
    # Remove non-digits
    cpf = re.sub(r'[^0-9]', '', cpf)
    
    if len(cpf) != 11:
        return False
    
    # Check for known invalid patterns
    if cpf == cpf[0] * 11:
        return False
    
    # Validate first digit
    sum1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digit1 = (sum1 * 10 % 11) % 10
    if digit1 != int(cpf[9]):
        return False
    
    # Validate second digit
    sum2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digit2 = (sum2 * 10 % 11) % 10
    if digit2 != int(cpf[10]):
        return False
    
    return True


def validate_crm(crm: str, state: str) -> bool:
    """Validate CRM format (basic validation)"""
    if not crm or not state:
        return False
    
    # Remove non-alphanumeric
    crm_clean = re.sub(r'[^0-9]', '', crm)
    
    # CRM should be 4-7 digits
    if not (4 <= len(crm_clean) <= 7):
        return False
    
    # State should be valid Brazilian state
    if state.upper() not in VALID_BRAZILIAN_STATES:
        return False
    
    return True


def validate_coren(coren: str, state: str) -> bool:
    """Validate COREN format (basic validation)"""
    if not coren or not state:
        return False
    
    # Remove non-alphanumeric
    coren_clean = re.sub(r'[^0-9]', '', coren)
    
    # COREN should be 5-9 digits
    if not (5 <= len(coren_clean) <= 9):
        return False
    
    # State should be valid Brazilian state
    if state.upper() not in VALID_BRAZILIAN_STATES:
        return False
    
    return True


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password meets minimum security requirements"""
    if len(password) < 8:
        return False, "Senha deve ter pelo menos 8 caracteres"
    if not re.search(r'[A-Z]', password):
        return False, "Senha deve conter pelo menos uma letra maiúscula"
    if not re.search(r'[a-z]', password):
        return False, "Senha deve conter pelo menos uma letra minúscula"
    if not re.search(r'[0-9]', password):
        return False, "Senha deve conter pelo menos um número"
    return True, ""


def validate_base64_image(data: str, max_size_mb: int = 10) -> tuple[bool, str]:
    """Validate base64 image data"""
    if not data:
        return True, ""
    
    # Handle data URI scheme
    if data.startswith('data:'):
        parts = data.split(',')
        if len(parts) != 2:
            return False, "Formato de imagem inválido"
        mime_part = parts[0]
        # Check if it's an image
        if not any(img_type in mime_part for img_type in ['image/jpeg', 'image/png', 'image/gif', 'image/webp']):
            return False, "Tipo de imagem não suportado"
        data = parts[1]
    
    # Check base64 validity and size
    try:
        decoded = base64.b64decode(data)
        size_mb = len(decoded) / (1024 * 1024)
        if size_mb > max_size_mb:
            return False, f"Imagem muito grande (máximo {max_size_mb}MB)"
    except Exception:
        return False, "Dados de imagem inválidos"
    
    return True, ""


def validate_email(email: str) -> bool:
    """Basic email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone: str) -> bool:
    """Validate Brazilian phone number"""
    if not phone:
        return True  # Phone is optional
    
    # Remove non-digits
    phone_clean = re.sub(r'[^0-9]', '', phone)
    
    # Should be 10 or 11 digits (with DDD)
    return len(phone_clean) in [10, 11]


def sanitize_string(value: str, max_length: int = 500) -> str:
    """Sanitize string input"""
    if not value:
        return ""
    # Remove control characters and trim
    sanitized = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', value)
    return sanitized.strip()[:max_length]
