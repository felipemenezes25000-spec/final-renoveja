"""
RenoveJá+ - Requests Router
Endpoints de solicitações: prescrições, exames, consultas
"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional

from models import (
    PrescriptionRequestCreate, ExamRequestCreate, ConsultationRequestCreate,
    RequestUpdate, DoctorApprovalRequest, DoctorRejectionRequest
)
from database import find_one, find_many, insert_one, update_one
from utils import (
    get_current_user, generate_uuid, now_iso,
    get_prescription_price, get_exam_price, calculate_consultation_price
)
from notifications_helper import notify_user, notify_available_doctors, notify_available_nurses
from config import PRESCRIPTION_PRICES, EXAM_PRICES

router = APIRouter(prefix="/requests", tags=["Pedidos"])


@router.post("/prescription")
async def create_prescription_request(request: Request, data: PrescriptionRequestCreate, token: str = None):
    """Criar solicitação de prescrição/receita"""
    user = await get_current_user(token, request)
    
    request_id = generate_uuid()
    price = get_prescription_price(data.prescription_type)
    
    request_data = {
        "id": request_id,
        "patient_id": user["id"],
        "patient_name": user.get("name"),
        "request_type": "prescription",
        "prescription_type": data.prescription_type,
        "medications": data.medications,
        "prescription_images": data.prescription_images,
        "notes": data.notes,
        "status": "pending_payment",
        "price": price,
        "created_at": now_iso()
    }
    
    await insert_one("requests", request_data)
    
    # Notify user
    await notify_user(
        insert_one, user["id"], "request_created",
        {"request_type": "receita", "request_id": request_id}
    )
    
    return request_data


@router.post("/exam")
async def create_exam_request(request: Request, data: ExamRequestCreate, token: str = None):
    """Criar solicitação de exame"""
    user = await get_current_user(token, request)
    
    request_id = generate_uuid()
    exam_type = data.exam_type or "laboratory"
    price = get_exam_price(exam_type)
    
    request_data = {
        "id": request_id,
        "patient_id": user["id"],
        "patient_name": user.get("name"),
        "request_type": "exam",
        "exam_type": exam_type,
        "exams": data.exams,
        "exam_images": data.exam_images,
        "exam_description": data.description,
        "notes": data.notes,
        "status": "pending_payment",
        "price": price,
        "created_at": now_iso()
    }
    
    await insert_one("requests", request_data)
    
    # Notify user
    await notify_user(
        insert_one, user["id"], "request_created",
        {"request_type": "exame", "request_id": request_id}
    )
    
    return request_data


@router.post("/consultation")
async def create_consultation_request(request: Request, data: ConsultationRequestCreate, token: str = None):
    """Criar solicitação de consulta"""
    user = await get_current_user(token, request)
    
    request_id = generate_uuid()
    price = calculate_consultation_price(data.specialty, data.duration)
    
    request_data = {
        "id": request_id,
        "patient_id": user["id"],
        "patient_name": user.get("name"),
        "request_type": "consultation",
        "specialty": data.specialty,
        "duration": data.duration,
        "scheduled_at": data.scheduled_at,
        "notes": data.notes,
        "status": "pending_payment",
        "price": price,
        "created_at": now_iso()
    }
    
    await insert_one("requests", request_data)
    
    # Notify user
    await notify_user(
        insert_one, user["id"], "request_created",
        {"request_type": "consulta", "request_id": request_id}
    )
    
    return request_data


@router.get("")
async def get_requests(request: Request, token: str = None, status: Optional[str] = None):
    """Listar solicitações do usuário"""
    user = await get_current_user(token, request)
    
    filters = {}
    
    # Filter by role
    role = user.get("role")
    if role == "patient":
        filters["patient_id"] = user["id"]
    elif role == "doctor":
        # Doctors see assigned requests or pending ones
        pass  # Complex filter handled below
    elif role == "nurse":
        # Nurses see exam requests
        filters["request_type"] = "exam"
    elif role == "admin":
        pass  # Admin sees all
    
    if status:
        filters["status"] = status
    
    # For doctors, we need a more complex query
    if role == "doctor":
        # Get assigned requests
        assigned = await find_many("requests", {"doctor_id": user["id"]})
        # Get pending requests (no doctor assigned)
        if not status or status in ["submitted", "pending"]:
            pending = await find_many("requests", {
                "doctor_id": {"is": "null"},
                "status": {"in": ["submitted", "pending"]},
                "request_type": {"in": ["prescription", "consultation"]}
            })
            return assigned + pending
        return assigned
    
    requests = await find_many("requests", filters if filters else None)
    return requests


@router.get("/{request_id}")
async def get_request(request: Request, request_id: str, token: str = None):
    """Obter detalhes de uma solicitação"""
    user = await get_current_user(token, request)
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # Check access
    role = user.get("role")
    user_id = user["id"]
    
    if role == "patient" and req.get("patient_id") != user_id:
        raise HTTPException(status_code=403, detail="Acesso negado")
    elif role == "doctor" and req.get("doctor_id") != user_id and req.get("patient_id") != user_id:
        # Doctor can see if assigned or if it's pending
        if req.get("status") not in ["submitted", "pending", "in_review"]:
            raise HTTPException(status_code=403, detail="Acesso negado")
    elif role == "nurse" and req.get("nurse_id") != user_id and req.get("patient_id") != user_id:
        if req.get("request_type") != "exam":
            raise HTTPException(status_code=403, detail="Acesso negado")
    
    return req


@router.put("/{request_id}")
async def update_request(request: Request, request_id: str, data: RequestUpdate, token: str = None):
    """Atualizar solicitação"""
    user = await get_current_user(token, request)
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # Check access (only assigned doctor/nurse or admin can update)
    role = user.get("role")
    if role not in ["admin", "doctor", "nurse"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    update_data = {}
    if data.status:
        update_data["status"] = data.status
    if data.notes:
        update_data["notes"] = data.notes
    if data.medications:
        update_data["medications"] = data.medications
    if data.exams:
        update_data["exams"] = data.exams
    
    if update_data:
        update_data["updated_at"] = now_iso()
        await update_one("requests", {"id": request_id}, update_data)
    
    return await find_one("requests", {"id": request_id})


@router.post("/{request_id}/accept")
async def accept_request(request: Request, request_id: str, token: str = None):
    """Médico aceita uma solicitação"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem aceitar solicitações")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("status") not in ["submitted", "pending", "paid"]:
        raise HTTPException(status_code=400, detail="Solicitação não pode ser aceita neste status")
    
    if req.get("doctor_id") and req.get("doctor_id") != user["id"]:
        raise HTTPException(status_code=400, detail="Solicitação já atribuída a outro médico")
    
    await update_one("requests", {"id": request_id}, {
        "doctor_id": user["id"],
        "doctor_name": user.get("name"),
        "status": "in_review",
        "assigned_at": now_iso(),
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "request_accepted",
        {"doctor_name": user.get("name"), "request_id": request_id}
    )
    
    return {"message": "Solicitação aceita com sucesso"}


@router.post("/{request_id}/approve")
async def approve_request(request: Request, request_id: str, data: DoctorApprovalRequest, token: str = None):
    """Médico aprova uma solicitação"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem aprovar solicitações")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("doctor_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a esta solicitação")
    
    update_data = {
        "status": "approved_pending_payment" if req.get("status") != "paid" else "approved",
        "approved_at": now_iso(),
        "approved_by": "doctor",
        "updated_at": now_iso()
    }
    
    if data.price:
        update_data["price"] = data.price
    if data.notes:
        update_data["notes"] = data.notes
    
    await update_one("requests", {"id": request_id}, update_data)
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "request_approved",
        {"request_id": request_id, "price": update_data.get("price", req.get("price"))}
    )
    
    return {"message": "Solicitação aprovada com sucesso"}


@router.post("/{request_id}/reject")
async def reject_request(request: Request, request_id: str, data: DoctorRejectionRequest, token: str = None):
    """Médico rejeita uma solicitação"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem rejeitar solicitações")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("doctor_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a esta solicitação")
    
    await update_one("requests", {"id": request_id}, {
        "status": "rejected",
        "rejection_reason": data.reason,
        "notes": data.notes,
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "request_rejected",
        {"request_id": request_id, "reason": data.reason}
    )
    
    return {"message": "Solicitação rejeitada"}


@router.post("/{request_id}/sign")
async def sign_request(request: Request, request_id: str, token: str = None):
    """Médico assina a receita/documento"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "doctor":
        raise HTTPException(status_code=403, detail="Apenas médicos podem assinar documentos")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("doctor_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a esta solicitação")
    
    if req.get("status") != "paid":
        raise HTTPException(status_code=400, detail="Solicitação precisa estar paga para ser assinada")
    
    # Get doctor profile for signature data
    doctor_profile = await find_one("doctor_profiles", {"user_id": user["id"]})
    
    signature_data = {
        "signed_by": user.get("name"),
        "crm": doctor_profile.get("crm") if doctor_profile else None,
        "crm_state": doctor_profile.get("crm_state") if doctor_profile else None,
        "signed_at": now_iso()
    }
    
    await update_one("requests", {"id": request_id}, {
        "status": "signed",
        "signature_data": signature_data,
        "signed_at": now_iso(),
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "request_signed",
        {"request_id": request_id}
    )
    
    return {"message": "Documento assinado com sucesso", "signature": signature_data}
