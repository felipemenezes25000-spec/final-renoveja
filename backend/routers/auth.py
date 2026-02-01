"""
RenoveJá+ - Auth Router
Endpoints de autenticação: registro, login, logout, etc.
"""

from fastapi import APIRouter, HTTPException, Request
from datetime import datetime

from models import (
    UserCreate, UserLogin, DoctorRegister, NurseRegister,
    Token, GoogleAuthRequest, ProfileUpdate, PushTokenUpdate
)
from database import find_one, find_many, insert_one, delete_one, update_one
from utils import (
    validate_password_strength, validate_cpf, validate_crm, validate_coren,
    hash_password, verify_password, generate_token, get_token_expiry,
    get_current_user, generate_uuid, now_iso
)
from notifications_helper import notify_admins

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=Token)
async def register(request: Request, data: UserCreate):
    """Registrar novo paciente"""
    is_valid_pwd, pwd_error = validate_password_strength(data.password)
    if not is_valid_pwd:
        raise HTTPException(status_code=400, detail=pwd_error)
    
    # Validate CPF if provided
    if data.cpf and not validate_cpf(data.cpf):
        raise HTTPException(status_code=400, detail="CPF inválido")
    
    existing = await find_one("users", {"email": data.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Este email já está cadastrado")
    
    user_id = generate_uuid()
    user_data = {
        "id": user_id,
        "name": data.name,
        "email": data.email.lower(),
        "password_hash": hash_password(data.password),
        "phone": data.phone,
        "cpf": data.cpf,
        "role": data.role if data.role in ["patient"] else "patient",  # Only allow patient role here
        "active": True,
        "created_at": now_iso()
    }
    
    await insert_one("users", user_data)
    
    token = generate_token()
    await insert_one("active_tokens", {
        "token": token,
        "user_id": user_id,
        "expires_at": get_token_expiry(),
        "created_at": now_iso()
    })
    
    # Notify admins about new user
    await notify_admins(
        insert_one, find_many, "admin_new_user",
        {"role": "paciente", "name": data.name, "email": data.email}
    )
    
    return Token(
        access_token=token,
        user={
            "id": user_id,
            "name": data.name,
            "email": data.email.lower(),
            "phone": data.phone,
            "cpf": data.cpf,
            "role": "patient",
            "avatar_url": None
        }
    )


@router.post("/register-doctor", response_model=Token)
async def register_doctor(request: Request, data: DoctorRegister):
    """Registrar novo médico"""
    # Validate password strength
    is_valid_pwd, pwd_error = validate_password_strength(data.password)
    if not is_valid_pwd:
        raise HTTPException(status_code=400, detail=pwd_error)
    
    # Validate CPF if provided
    if data.cpf and not validate_cpf(data.cpf):
        raise HTTPException(status_code=400, detail="CPF inválido")
    
    # Validate CRM
    if not validate_crm(data.crm, data.crm_state):
        raise HTTPException(status_code=400, detail="CRM inválido. Verifique o número e o estado.")
    
    existing = await find_one("users", {"email": data.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Este email já está cadastrado")
    
    user_id = generate_uuid()
    user_data = {
        "id": user_id,
        "name": data.name,
        "email": data.email.lower(),
        "password_hash": hash_password(data.password),
        "phone": data.phone,
        "cpf": data.cpf,
        "role": "doctor",
        "active": True,
        "created_at": now_iso()
    }
    
    await insert_one("users", user_data)
    
    profile_id = generate_uuid()
    doctor_profile = {
        "id": profile_id,
        "user_id": user_id,
        "crm": data.crm.upper(),
        "crm_state": data.crm_state.upper(),
        "specialty": data.specialty,
        "available": False,  # Start as unavailable until verified
        "created_at": now_iso()
    }
    await insert_one("doctor_profiles", doctor_profile)
    
    token = generate_token()
    await insert_one("active_tokens", {
        "token": token,
        "user_id": user_id,
        "expires_at": get_token_expiry(),
        "created_at": now_iso()
    })
    
    return Token(
        access_token=token,
        user={
            "id": user_id,
            "name": data.name,
            "email": data.email.lower(),
            "phone": data.phone,
            "role": "doctor",
            "avatar_url": None,
            "doctor_profile": doctor_profile
        }
    )


@router.post("/register-nurse", response_model=Token)
async def register_nurse(request: Request, data: NurseRegister):
    """Registrar novo enfermeiro"""
    # Validate password strength
    is_valid_pwd, pwd_error = validate_password_strength(data.password)
    if not is_valid_pwd:
        raise HTTPException(status_code=400, detail=pwd_error)
    
    # Validate CPF if provided
    if data.cpf and not validate_cpf(data.cpf):
        raise HTTPException(status_code=400, detail="CPF inválido")
    
    # Validate COREN
    if not validate_coren(data.coren, data.coren_state):
        raise HTTPException(status_code=400, detail="COREN inválido. Verifique o número e o estado.")
    
    existing = await find_one("users", {"email": data.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Este email já está cadastrado")
    
    user_id = generate_uuid()
    user_data = {
        "id": user_id,
        "name": data.name,
        "email": data.email.lower(),
        "password_hash": hash_password(data.password),
        "phone": data.phone,
        "cpf": data.cpf,
        "role": "nurse",
        "active": True,
        "created_at": now_iso()
    }
    
    await insert_one("users", user_data)
    
    profile_id = generate_uuid()
    nurse_profile = {
        "id": profile_id,
        "user_id": user_id,
        "coren": data.coren.upper(),
        "coren_state": data.coren_state.upper(),
        "specialty": data.specialty or "Enfermagem Geral",
        "available": False,  # Start as unavailable until verified
        "created_at": now_iso()
    }
    await insert_one("nurse_profiles", nurse_profile)
    
    token = generate_token()
    await insert_one("active_tokens", {
        "token": token,
        "user_id": user_id,
        "expires_at": get_token_expiry(),
        "created_at": now_iso()
    })
    
    return Token(
        access_token=token,
        user={
            "id": user_id,
            "name": data.name,
            "email": data.email.lower(),
            "phone": data.phone,
            "role": "nurse",
            "avatar_url": None,
            "nurse_profile": nurse_profile
        }
    )


@router.post("/login", response_model=Token)
async def login(request: Request, data: UserLogin):
    """Login de usuário"""
    user = await find_one("users", {"email": data.email.lower()})
    if not user:
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")
    
    # Check if user is active
    if not user.get("active", True):
        raise HTTPException(status_code=401, detail="Conta desativada. Entre em contato com o suporte.")
    
    if not verify_password(data.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")
    
    token = generate_token()
    await insert_one("active_tokens", {
        "token": token,
        "user_id": user["id"],
        "expires_at": get_token_expiry(),
        "created_at": now_iso()
    })
    
    # Get profiles if applicable
    doctor_profile = None
    nurse_profile = None
    
    if user.get("role") == "doctor":
        doctor_profile = await find_one("doctor_profiles", {"user_id": user["id"]})
    elif user.get("role") == "nurse":
        nurse_profile = await find_one("nurse_profiles", {"user_id": user["id"]})
    
    user_response = {
        "id": user["id"],
        "name": user.get("name"),
        "email": user.get("email"),
        "phone": user.get("phone"),
        "cpf": user.get("cpf"),
        "role": user.get("role"),
        "avatar_url": user.get("avatar_url"),
    }
    
    if doctor_profile:
        user_response["doctor_profile"] = doctor_profile
    if nurse_profile:
        user_response["nurse_profile"] = nurse_profile
    
    return Token(access_token=token, user=user_response)


@router.post("/logout")
async def logout(request: Request, token: str = None):
    """Logout - invalidar token"""
    from utils.auth import extract_token
    
    extracted_token = extract_token(request, token)
    if not extracted_token:
        raise HTTPException(status_code=400, detail="Token obrigatório")
    
    # Verify token exists before deleting
    token_record = await find_one("active_tokens", {"token": extracted_token})
    if not token_record:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    await delete_one("active_tokens", {"token": extracted_token})
    return {"message": "Logout realizado com sucesso"}


@router.get("/me")
async def get_me(request: Request, token: str = None):
    """Obter dados do usuário logado"""
    user = await get_current_user(token, request)
    
    # Get profiles if applicable
    doctor_profile = None
    nurse_profile = None
    
    if user.get("role") == "doctor":
        doctor_profile = await find_one("doctor_profiles", {"user_id": user["id"]})
    elif user.get("role") == "nurse":
        nurse_profile = await find_one("nurse_profiles", {"user_id": user["id"]})
    
    response = {
        "id": user["id"],
        "name": user.get("name"),
        "email": user.get("email"),
        "phone": user.get("phone"),
        "cpf": user.get("cpf"),
        "role": user.get("role"),
        "avatar_url": user.get("avatar_url"),
        "birth_date": user.get("birth_date"),
        "address": user.get("address"),
    }
    
    if doctor_profile:
        response["doctor_profile"] = doctor_profile
    if nurse_profile:
        response["nurse_profile"] = nurse_profile
    
    return response


@router.post("/google")
async def google_auth(data: GoogleAuthRequest):
    """Autenticação via Google OAuth"""
    # This would typically validate the Google ID token
    # For now, return a placeholder error
    raise HTTPException(
        status_code=501, 
        detail="Autenticação Google não configurada. Configure GOOGLE_CLIENT_ID."
    )
