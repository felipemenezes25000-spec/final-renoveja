"""
RenoveJá+ - Queue Router
Endpoints de gerenciamento de fila e atribuição
"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional

from database import find_one, find_many, update_one, count_docs
from utils import get_current_user, require_admin, now_iso

router = APIRouter(prefix="/queue", tags=["Fila"])


@router.get("/stats")
async def get_queue_stats(request: Request, token: str = None):
    """Obter estatísticas da fila"""
    user = await get_current_user(token, request)
    
    # Only admin and medical staff can see queue stats
    if user.get("role") not in ["admin", "doctor", "nurse"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    # Count pending requests
    pending_prescriptions = await count_docs("requests", {
        "request_type": "prescription",
        "doctor_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]}
    })
    
    pending_exams = await count_docs("requests", {
        "request_type": "exam",
        "nurse_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]}
    })
    
    pending_consultations = await count_docs("requests", {
        "request_type": "consultation",
        "doctor_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]}
    })
    
    # Count available staff
    available_doctors = await count_docs("doctor_profiles", {"available": True})
    available_nurses = await count_docs("nurse_profiles", {"available": True})
    
    # Count in-progress
    in_review = await count_docs("requests", {"status": {"in": ["in_review", "in_nursing_review", "analyzing"]}})
    
    return {
        "pending": {
            "prescriptions": pending_prescriptions,
            "exams": pending_exams,
            "consultations": pending_consultations,
            "total": pending_prescriptions + pending_exams + pending_consultations
        },
        "in_progress": in_review,
        "available_staff": {
            "doctors": available_doctors,
            "nurses": available_nurses
        }
    }


@router.post("/auto-assign")
async def auto_assign_queue(request: Request, token: str = None):
    """Auto-atribuir solicitações pendentes (apenas admin)"""
    user = await get_current_user(token, request)
    await require_admin(user)
    
    assigned = 0
    
    # Get pending prescription/consultation requests
    pending = await find_many("requests", {
        "doctor_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]},
        "request_type": {"in": ["prescription", "consultation"]}
    })
    
    # Get available doctors
    available_doctors = await find_many("doctor_profiles", {"available": True})
    
    if not available_doctors:
        return {"message": "Nenhum médico disponível", "assigned": 0}
    
    # Simple round-robin assignment
    doctor_index = 0
    for req in pending:
        doctor_profile = available_doctors[doctor_index % len(available_doctors)]
        doctor_user = await find_one("users", {"id": doctor_profile["user_id"]})
        
        if doctor_user:
            await update_one("requests", {"id": req["id"]}, {
                "doctor_id": doctor_user["id"],
                "doctor_name": doctor_user.get("name"),
                "status": "in_review",
                "assigned_at": now_iso(),
                "updated_at": now_iso()
            })
            assigned += 1
            doctor_index += 1
    
    # Get pending exam requests
    pending_exams = await find_many("requests", {
        "nurse_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]},
        "request_type": "exam"
    })
    
    # Get available nurses
    available_nurses = await find_many("nurse_profiles", {"available": True})
    
    if available_nurses:
        nurse_index = 0
        for req in pending_exams:
            nurse_profile = available_nurses[nurse_index % len(available_nurses)]
            nurse_user = await find_one("users", {"id": nurse_profile["user_id"]})
            
            if nurse_user:
                await update_one("requests", {"id": req["id"]}, {
                    "nurse_id": nurse_user["id"],
                    "nurse_name": nurse_user.get("name"),
                    "status": "in_nursing_review",
                    "assigned_at": now_iso(),
                    "updated_at": now_iso()
                })
                assigned += 1
                nurse_index += 1
    
    return {"message": f"{assigned} solicitações atribuídas", "assigned": assigned}


@router.post("/assign/{request_id}")
async def assign_request(request: Request, request_id: str, token: str = None, doctor_id: Optional[str] = None):
    """Atribuir solicitação a um médico específico"""
    user = await get_current_user(token, request)
    
    # Admin or doctors can assign
    if user.get("role") not in ["admin", "doctor"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # If no doctor_id provided and user is doctor, assign to self
    target_doctor_id = doctor_id or user["id"]
    
    # Verify target is a doctor
    target_user = await find_one("users", {"id": target_doctor_id})
    if not target_user or target_user.get("role") != "doctor":
        raise HTTPException(status_code=400, detail="Usuário não é um médico")
    
    await update_one("requests", {"id": request_id}, {
        "doctor_id": target_doctor_id,
        "doctor_name": target_user.get("name"),
        "status": "in_review",
        "assigned_at": now_iso(),
        "updated_at": now_iso()
    })
    
    return {"message": f"Solicitação atribuída a {target_user.get('name')}"}
