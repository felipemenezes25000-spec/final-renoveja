"""
RenoveJá+ - Funções de Autenticação
Helpers para hash de senha, geração de token, extração de token, etc.
"""

import hashlib
import secrets
import bcrypt
from datetime import datetime, timedelta
from fastapi import HTTPException, Request

from database import find_one, delete_one
from config import TOKEN_EXPIRATION_HOURS


def hash_password(password: str) -> str:
    """Hash password using bcrypt (more secure than SHA256)"""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """
    Verify password against hash.
    Supports both bcrypt (new) and SHA256 (legacy) for backward compatibility.
    """
    if not hashed:
        return False
    
    # Try bcrypt first (new format - starts with $2b$ or $2a$)
    if hashed.startswith('$2'):
        try:
            return bcrypt.checkpw(password.encode(), hashed.encode())
        except Exception:
            return False
    
    # Fallback to SHA256 for legacy passwords
    return hashlib.sha256(password.encode()).hexdigest() == hashed


def generate_token() -> str:
    """Generate a secure random token"""
    return secrets.token_urlsafe(32)


def get_token_expiry() -> str:
    """Get token expiry datetime as ISO string"""
    return (datetime.utcnow() + timedelta(hours=TOKEN_EXPIRATION_HOURS)).isoformat()


def extract_token(request: Request = None, token: str = None) -> str:
    """
    Extract token from either:
    1. Authorization header (Bearer token) - preferred
    2. Query parameter 'token' - for backward compatibility
    """
    # Try Authorization header first
    if request:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:]  # Remove "Bearer " prefix
    
    # Fallback to query parameter
    if token:
        return token
    
    return None


async def get_current_user(token: str = None, request: Request = None):
    """
    Get current user from token.
    Token can be provided via:
    - Authorization: Bearer <token> header
    - ?token=<token> query parameter
    """
    extracted_token = extract_token(request, token)
    
    if not extracted_token:
        raise HTTPException(status_code=401, detail="Token não fornecido")
    
    token_record = await find_one("active_tokens", {"token": extracted_token})
    if not token_record:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")
    
    # Check token expiration
    expires_at = token_record.get("expires_at")
    if expires_at:
        try:
            expiry_time = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if datetime.utcnow() > expiry_time.replace(tzinfo=None):
                # Token expired - delete it
                await delete_one("active_tokens", {"token": extracted_token})
                raise HTTPException(status_code=401, detail="Token expirado. Faça login novamente.")
        except ValueError:
            pass  # If expiry parsing fails, continue (backward compatibility)
    
    user = await find_one("users", {"id": token_record["user_id"]})
    if not user:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    
    # Check if user is active
    if not user.get("active", True):
        raise HTTPException(status_code=401, detail="Conta desativada")
    
    return user


async def require_role(user: dict, allowed_roles: list):
    """Check if user has one of the allowed roles"""
    if user.get("role") not in allowed_roles:
        raise HTTPException(
            status_code=403, 
            detail=f"Acesso negado. Requer role: {', '.join(allowed_roles)}"
        )
    return user


async def require_admin(user: dict):
    """Check if user is admin"""
    return await require_role(user, ["admin"])


async def require_doctor(user: dict):
    """Check if user is doctor"""
    return await require_role(user, ["doctor"])


async def require_nurse(user: dict):
    """Check if user is nurse"""
    return await require_role(user, ["nurse"])


async def require_medical_staff(user: dict):
    """Check if user is doctor or nurse"""
    return await require_role(user, ["doctor", "nurse"])
