"""
RenoveJá+ - Notifications Router
Endpoints de notificações do usuário
"""

from fastapi import APIRouter, HTTPException, Request

from database import find_one, find_many, update_one
from utils import get_current_user, now_iso

router = APIRouter(prefix="/notifications", tags=["Notificações"])


@router.get("")
async def get_notifications(request: Request, token: str = None, unread_only: bool = False):
    """Listar notificações do usuário"""
    user = await get_current_user(token, request)
    
    filters = {"user_id": user["id"]}
    if unread_only:
        filters["read"] = False
    
    notifications = await find_many(
        "notifications",
        filters,
        order="created_at.desc",
        limit=50
    )
    
    return notifications


@router.put("/{notification_id}/read")
async def mark_notification_read(request: Request, notification_id: str, token: str = None):
    """Marcar notificação como lida"""
    user = await get_current_user(token, request)
    
    notification = await find_one("notifications", {"id": notification_id})
    if not notification:
        raise HTTPException(status_code=404, detail="Notificação não encontrada")
    
    # Verify ownership
    if notification.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    await update_one("notifications", {"id": notification_id}, {
        "read": True,
        "updated_at": now_iso()
    })
    
    return {"message": "Notificação marcada como lida"}


@router.put("/read-all")
async def mark_all_notifications_read(request: Request, token: str = None):
    """Marcar todas notificações como lidas"""
    user = await get_current_user(token, request)
    
    notifications = await find_many("notifications", {
        "user_id": user["id"],
        "read": False
    })
    
    count = 0
    for notif in notifications:
        await update_one("notifications", {"id": notif["id"]}, {"read": True})
        count += 1
    
    return {"message": f"{count} notificações marcadas como lidas"}


@router.get("/unread-count")
async def get_unread_count(request: Request, token: str = None):
    """Obter contagem de notificações não lidas"""
    user = await get_current_user(token, request)
    
    notifications = await find_many("notifications", {
        "user_id": user["id"],
        "read": False
    })
    
    return {"unread_count": len(notifications)}
