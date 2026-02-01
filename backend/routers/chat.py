"""
RenoveJá+ - Chat Router
Endpoints de mensagens entre paciente e profissional
"""

from fastapi import APIRouter, HTTPException, Request

from models import MessageCreate
from database import find_one, find_many, insert_one, update_one
from utils import get_current_user, generate_uuid, now_iso
from notifications_helper import notify_user

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.get("/{request_id}")
async def get_messages(request: Request, request_id: str, token: str = None):
    """Obter mensagens de uma solicitação"""
    user = await get_current_user(token, request)
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    user_id = user["id"]
    role = user.get("role")
    
    has_access = (
        req.get("patient_id") == user_id or
        req.get("doctor_id") == user_id or
        req.get("nurse_id") == user_id or
        role == "admin"
    )
    
    if not has_access:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    messages = await find_many("chat_messages", {"request_id": request_id}, order="created_at.asc")
    
    for msg in messages:
        if msg.get("sender_id") != user_id and not msg.get("read"):
            await update_one("chat_messages", {"id": msg["id"]}, {"read": True})
    
    return messages


@router.post("")
async def send_message(request: Request, data: MessageCreate, token: str = None):
    """Enviar mensagem"""
    user = await get_current_user(token, request)
    
    req = await find_one("requests", {"id": data.request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    user_id = user["id"]
    role = user.get("role")
    
    has_access = (
        req.get("patient_id") == user_id or
        req.get("doctor_id") == user_id or
        req.get("nurse_id") == user_id or
        role == "admin"
    )
    
    if not has_access:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    message_id = generate_uuid()
    message_data = {
        "id": message_id,
        "request_id": data.request_id,
        "sender_id": user_id,
        "sender_name": user.get("name"),
        "sender_type": role,
        "message": data.message,
        "read": False,
        "created_at": now_iso()
    }
    
    await insert_one("chat_messages", message_data)
    
    if role == "patient":
        if req.get("doctor_id"):
            await notify_user(insert_one, req["doctor_id"], "new_chat_message",
                {"sender_name": user.get("name"), "request_id": data.request_id})
        if req.get("nurse_id"):
            await notify_user(insert_one, req["nurse_id"], "new_chat_message",
                {"sender_name": user.get("name"), "request_id": data.request_id})
    else:
        await notify_user(insert_one, req["patient_id"], "new_chat_message",
            {"sender_name": user.get("name"), "request_id": data.request_id})
    
    return message_data


@router.put("/{request_id}/read")
async def mark_chat_as_read(request: Request, request_id: str, token: str = None):
    """Marcar todas as mensagens como lidas"""
    user = await get_current_user(token, request)
    
    messages = await find_many("chat_messages", {"request_id": request_id, "read": False})
    
    count = 0
    for msg in messages:
        if msg.get("sender_id") != user["id"]:
            await update_one("chat_messages", {"id": msg["id"]}, {"read": True})
            count += 1
    
    return {"message": f"{count} mensagens marcadas como lidas"}


@router.get("/{request_id}/unread")
async def get_unread_count(request: Request, request_id: str, token: str = None):
    """Obter contagem de mensagens não lidas"""
    user = await get_current_user(token, request)
    
    messages = await find_many("chat_messages", {"request_id": request_id, "read": False})
    unread = sum(1 for msg in messages if msg.get("sender_id") != user["id"])
    
    return {"unread_count": unread}
