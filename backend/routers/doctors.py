"""
RenoveJá+ - Doctors Router
Endpoints para médicos: fila, disponibilidade, etc.
"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional

from database import find_one, find_many, update_one
from utils import get_current_user, now_iso

router = APIRouter(tags=["Médicos"])


@router.get("/doctors")
async def get_doctors(specialty: Optional[str] = None):
    """Listar médicos disponíveis"""
    filters = {"available": True}
    
    if specialty:
        filters["specialty"] = specialty
    
    profiles = await find_many("doctor_profiles", filters)
    
    # Get user info for each profile
    doctors = []
    for profile in profiles:
        user = await find_one("users", {"id": profile["user_id"]})
        if user and user.get("active", True):
            doctors.append({
                "id": profile["user_id"],
                "name": user.get("name"),
                "crm": profile.get("crm"),
                "crm_state": profile.get("crm_state"),
                "specialty": profile.get("specialty"),
                "rating": profile.get("rating", 5.0),
                "total_consultations": profile.get("total_consultations", 0),
                "available": profile.get("available", False),
                "avatar_url": user.get("avatar_url")
            })
    
    return doctors


@router.get("/doctors/queue")
async def get_doctor_queue(request: Request, token: str = None):
    """Obter fila de solicitações para o médico"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem acessar a fila")
    
    doctor_id = user["id"]
    
    # Pending requests (not assigned to any doctor)
    pending = await find_many("requests", {
        "doctor_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]},
        "request_type": {"in": ["prescription", "consultation"]}
    })
    
    # Requests assigned to this doctor in analysis
    analyzing = await find_many("requests", {
        "doctor_id": doctor_id,
        "status": {"in": ["in_review", "analyzing"]}
    })
    
    # Requests forwarded from nursing
    forwarded = await find_many("requests", {
        "doctor_id": doctor_id,
        "status": "in_medical_review"
    })
    
    # Awaiting payment (approved by this doctor)
    awaiting_payment = await find_many("requests", {
        "doctor_id": doctor_id,
        "status": "approved_pending_payment"
    })
    
    # Awaiting signature (paid, needs doctor signature)
    awaiting_signature = await find_many("requests", {
        "doctor_id": doctor_id,
        "status": "paid"
    })
    
    # Completed (signed)
    completed = await find_many("requests", {
        "doctor_id": doctor_id,
        "status": {"in": ["signed", "delivered", "completed"]}
    })
    
    return {
        "pending": pending,
        "analyzing": analyzing,
        "forwarded_from_nursing": forwarded,
        "awaiting_payment": awaiting_payment,
        "awaiting_signature": awaiting_signature,
        "completed": completed[:20]  # Limit completed to last 20
    }


@router.put("/doctor/availability")
async def update_doctor_availability(request: Request, available: bool, token: str = None):
    """Atualizar disponibilidade do médico"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem alterar disponibilidade")
    
    profile = await find_one("doctor_profiles", {"user_id": user["id"]})
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil de médico não encontrado")
    
    await update_one("doctor_profiles", {"user_id": user["id"]}, {
        "available": available,
        "updated_at": now_iso()
    })
    
    return {"message": f"Disponibilidade atualizada para {'disponível' if available else 'indisponível'}"}


@router.get("/doctor/consultation-queue")
async def get_doctor_consultation_queue(request: Request, token: str = None):
    """Obter fila de teleconsultas para o médico"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem acessar a fila")
    
    doctor_id = user["id"]
    
    # Pending consultations
    pending = await find_many("requests", {
        "request_type": "consultation",
        "doctor_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]}
    })
    
    # Assigned consultations
    assigned = await find_many("requests", {
        "request_type": "consultation",
        "doctor_id": doctor_id,
        "status": {"in": ["in_review", "in_progress"]}
    })
    
    # Today's scheduled consultations
    scheduled = await find_many("requests", {
        "request_type": "consultation",
        "doctor_id": doctor_id,
        "status": "paid"
    })
    
    return {
        "pending": pending,
        "assigned": assigned,
        "scheduled": scheduled
    }
