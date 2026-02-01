"""
RenoveJá+ - Video Router
Endpoints de videochamada e consulta
"""

from fastapi import APIRouter, HTTPException, Request
import uuid

from models import VideoRoomCreate
from database import find_one, find_many, insert_one, update_one
from utils import get_current_user, now_iso
from notifications_helper import notify_user
from config import JITSI_SERVER, DAILY_API_KEY

router = APIRouter(tags=["Vídeo"])


def generate_room_name() -> str:
    """Generate a unique room name"""
    return f"renoveja-{uuid.uuid4().hex[:12]}"


def get_jitsi_room_url(room_name: str) -> str:
    """Get Jitsi Meet room URL"""
    return f"https://{JITSI_SERVER}/{room_name}"


@router.post("/video/create-room")
async def create_video_room(request: Request, data: VideoRoomCreate, token: str = None):
    """Criar sala de vídeo para consulta"""
    user = await get_current_user(token, request)
    
    # Verify request exists
    req = await find_one("requests", {"id": data.request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # Check access (doctor or patient of the request)
    user_id = user["id"]
    if user_id not in [req.get("patient_id"), req.get("doctor_id")] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    # Check if room already exists
    if req.get("video_room"):
        return req["video_room"]
    
    room_name = data.room_name or generate_room_name()
    room_url = get_jitsi_room_url(room_name)
    
    video_room = {
        "room_name": room_name,
        "room_url": room_url,
        "provider": "jitsi",
        "created_at": now_iso(),
        "created_by": user_id
    }
    
    # If Daily.co is configured, use it instead
    if DAILY_API_KEY:
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.daily.co/v1/rooms",
                    headers={"Authorization": f"Bearer {DAILY_API_KEY}"},
                    json={"name": room_name, "privacy": "private"}
                )
                if response.status_code == 200:
                    daily_room = response.json()
                    video_room = {
                        "room_name": daily_room.get("name"),
                        "room_url": daily_room.get("url"),
                        "provider": "daily",
                        "created_at": now_iso(),
                        "created_by": user_id
                    }
        except Exception:
            pass  # Fallback to Jitsi
    
    # Save room to request
    await update_one("requests", {"id": data.request_id}, {
        "video_room": video_room,
        "updated_at": now_iso()
    })
    
    return video_room


@router.get("/video/room/{request_id}")
async def get_video_room(request: Request, request_id: str, token: str = None):
    """Obter sala de vídeo da consulta"""
    user = await get_current_user(token, request)
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # Check access
    user_id = user["id"]
    if user_id not in [req.get("patient_id"), req.get("doctor_id")] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    if not req.get("video_room"):
        raise HTTPException(status_code=404, detail="Sala de vídeo não criada")
    
    return req["video_room"]


@router.post("/consultation/start/{request_id}")
async def start_consultation(request: Request, request_id: str, token: str = None):
    """Iniciar consulta"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem iniciar consultas")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("doctor_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a esta consulta")
    
    if req.get("request_type") != "consultation":
        raise HTTPException(status_code=400, detail="Esta solicitação não é uma consulta")
    
    await update_one("requests", {"id": request_id}, {
        "status": "in_progress",
        "consultation_started_at": now_iso(),
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "consultation_starting",
        {"doctor_name": user.get("name"), "request_id": request_id}
    )
    
    return {"message": "Consulta iniciada"}


@router.post("/consultation/end/{request_id}")
async def end_consultation(request: Request, request_id: str, token: str = None, notes: str = None):
    """Encerrar consulta"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem encerrar consultas")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("doctor_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a esta consulta")
    
    # Calculate duration
    started_at = req.get("consultation_started_at")
    duration_minutes = 0
    if started_at:
        from datetime import datetime
        try:
            start = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
            end = datetime.utcnow()
            duration_minutes = int((end - start.replace(tzinfo=None)).total_seconds() / 60)
        except:
            pass
    
    await update_one("requests", {"id": request_id}, {
        "status": "completed",
        "consultation_ended_at": now_iso(),
        "consultation_duration_minutes": duration_minutes,
        "consultation_notes": notes,
        "completed_at": now_iso(),
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "consultation_ended",
        {"doctor_name": user.get("name"), "request_id": request_id}
    )
    
    return {"message": "Consulta encerrada", "duration_minutes": duration_minutes}
