"""
RenoveJá+ - Admin Router
Endpoints administrativos: estatísticas, gestão de usuários
"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional

from models import UserStatusUpdate
from database import find_one, find_many, update_one, count_docs
from utils import get_current_user, require_admin, now_iso

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats")
async def get_admin_stats(request: Request, token: str = None):
    """Obter estatísticas gerais (apenas admin)"""
    user = await get_current_user(token, request)
    await require_admin(user)
    
    # Count users by role
    total_users = await count_docs("users")
    patients = await count_docs("users", {"role": "patient"})
    doctors = await count_docs("users", {"role": "doctor"})
    nurses = await count_docs("users", {"role": "nurse"})
    
    # Count requests by status
    total_requests = await count_docs("requests")
    pending_requests = await count_docs("requests", {"status": {"in": ["submitted", "pending"]}})
    in_review = await count_docs("requests", {"status": {"in": ["in_review", "in_nursing_review", "in_medical_review"]}})
    completed = await count_docs("requests", {"status": {"in": ["signed", "delivered", "completed"]}})
    
    # Count payments
    total_payments = await count_docs("payments")
    completed_payments = await count_docs("payments", {"status": "completed"})
    
    # Get recent activity
    recent_requests = await find_many("requests", order="created_at.desc", limit=10)
    recent_payments = await find_many("payments", {"status": "completed"}, order="paid_at.desc", limit=10)
    
    return {
        "users": {
            "total": total_users,
            "patients": patients,
            "doctors": doctors,
            "nurses": nurses
        },
        "requests": {
            "total": total_requests,
            "pending": pending_requests,
            "in_review": in_review,
            "completed": completed
        },
        "payments": {
            "total": total_payments,
            "completed": completed_payments
        },
        "recent_requests": recent_requests,
        "recent_payments": recent_payments
    }


@router.get("/users")
async def get_admin_users(request: Request, token: str = None, role: Optional[str] = None):
    """Listar usuários (apenas admin)"""
    user = await get_current_user(token, request)
    await require_admin(user)
    
    filters = {}
    if role:
        filters["role"] = role
    
    users = await find_many("users", filters if filters else None, order="created_at.desc", limit=100)
    
    # Remove sensitive data
    for u in users:
        u.pop("password_hash", None)
    
    return users


@router.get("/users/{user_id}")
async def get_admin_user(request: Request, user_id: str, token: str = None):
    """Obter detalhes de um usuário (apenas admin)"""
    user = await get_current_user(token, request)
    await require_admin(user)
    
    target_user = await find_one("users", {"id": user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Remove sensitive data
    target_user.pop("password_hash", None)
    
    # Get profile if applicable
    if target_user.get("role") == "doctor":
        profile = await find_one("doctor_profiles", {"user_id": user_id})
        target_user["doctor_profile"] = profile
    elif target_user.get("role") == "nurse":
        profile = await find_one("nurse_profiles", {"user_id": user_id})
        target_user["nurse_profile"] = profile
    
    # Get request stats
    requests = await find_many("requests", {"patient_id": user_id})
    target_user["request_count"] = len(requests)
    
    return target_user


@router.put("/users/{user_id}/status")
async def update_user_status(request: Request, user_id: str, data: UserStatusUpdate, token: str = None):
    """Ativar/desativar usuário (apenas admin)"""
    user = await get_current_user(token, request)
    await require_admin(user)
    
    target_user = await find_one("users", {"id": user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Don't allow deactivating yourself
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Você não pode desativar sua própria conta")
    
    await update_one("users", {"id": user_id}, {
        "active": data.active,
        "updated_at": now_iso()
    })
    
    status_text = "ativado" if data.active else "desativado"
    return {"message": f"Usuário {status_text} com sucesso"}


@router.get("/reports")
async def get_admin_reports(request: Request, token: str = None, period: str = "month"):
    """Obter relatórios (apenas admin)"""
    user = await get_current_user(token, request)
    await require_admin(user)
    
    # Get all requests and payments for reporting
    requests = await find_many("requests", order="created_at.desc", limit=1000)
    payments = await find_many("payments", {"status": "completed"}, order="paid_at.desc", limit=1000)
    
    # Calculate totals
    total_revenue = sum(p.get("amount", 0) for p in payments)
    
    # Count by type
    prescriptions = len([r for r in requests if r.get("request_type") == "prescription"])
    exams = len([r for r in requests if r.get("request_type") == "exam"])
    consultations = len([r for r in requests if r.get("request_type") == "consultation"])
    
    # Count by status
    status_counts = {}
    for r in requests:
        status = r.get("status", "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
    
    return {
        "period": period,
        "total_requests": len(requests),
        "total_payments": len(payments),
        "total_revenue": total_revenue,
        "by_type": {
            "prescription": prescriptions,
            "exam": exams,
            "consultation": consultations
        },
        "by_status": status_counts
    }
