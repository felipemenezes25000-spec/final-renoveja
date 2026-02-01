"""
RenoveJá+ - Profile Router
Endpoints de perfil do usuário e push notifications
"""

from fastapi import APIRouter, HTTPException, Request

from models import ProfileUpdate, PushTokenUpdate
from database import find_one, update_one
from utils import get_current_user, validate_cpf, now_iso

router = APIRouter(tags=["Perfil"])


@router.put("/profile")
async def update_profile(request: Request, data: ProfileUpdate, token: str = None):
    """Atualizar perfil do usuário"""
    user = await get_current_user(token, request)
    
    update_data = {}
    
    if data.name is not None:
        update_data["name"] = data.name
    
    if data.phone is not None:
        update_data["phone"] = data.phone
    
    if data.cpf is not None:
        if data.cpf and not validate_cpf(data.cpf):
            raise HTTPException(status_code=400, detail="CPF inválido")
        update_data["cpf"] = data.cpf
    
    if data.birth_date is not None:
        update_data["birth_date"] = data.birth_date
    
    if data.avatar_url is not None:
        update_data["avatar_url"] = data.avatar_url
    
    if data.address is not None:
        update_data["address"] = data.address
    
    if update_data:
        update_data["updated_at"] = now_iso()
        await update_one("users", {"id": user["id"]}, update_data)
    
    # Return updated user
    updated_user = await find_one("users", {"id": user["id"]})
    
    return {
        "id": updated_user["id"],
        "name": updated_user.get("name"),
        "email": updated_user.get("email"),
        "phone": updated_user.get("phone"),
        "cpf": updated_user.get("cpf"),
        "role": updated_user.get("role"),
        "avatar_url": updated_user.get("avatar_url"),
        "birth_date": updated_user.get("birth_date"),
        "address": updated_user.get("address"),
    }


@router.post("/push-token")
async def update_push_token(request: Request, data: PushTokenUpdate, token: str = None):
    """Registrar token de push notification"""
    user = await get_current_user(token, request)
    
    await update_one("users", {"id": user["id"]}, {
        "push_token": data.push_token,
        "updated_at": now_iso()
    })
    
    return {"message": "Push token atualizado com sucesso"}


@router.delete("/push-token")
async def delete_push_token(request: Request, token: str = None):
    """Remover token de push notification"""
    user = await get_current_user(token, request)
    
    await update_one("users", {"id": user["id"]}, {
        "push_token": None,
        "updated_at": now_iso()
    })
    
    return {"message": "Push token removido com sucesso"}
