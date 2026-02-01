"""
RenoveJá+ - Nursing Router
Endpoints para enfermeiros: fila de exames, triagem, etc.
"""

from fastapi import APIRouter, HTTPException, Request

from models import NursingApprovalRequest, NursingRejectionRequest, NursingForwardRequest
from database import find_one, find_many, insert_one, update_one
from utils import get_current_user, now_iso
from notifications_helper import notify_user, notify_available_doctors

router = APIRouter(prefix="/nursing", tags=["Enfermagem"])


@router.get("/queue")
async def get_nursing_queue(request: Request, token: str = None):
    """Obter fila de exames para enfermagem"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "nurse":
        raise HTTPException(status_code=403, detail="Apenas enfermeiros podem acessar a fila")
    
    nurse_id = user["id"]
    
    # Pending exam requests (not assigned)
    pending = await find_many("requests", {
        "request_type": "exam",
        "nurse_id": {"is": "null"},
        "status": {"in": ["submitted", "pending", "paid"]}
    })
    
    # Requests assigned to this nurse
    analyzing = await find_many("requests", {
        "nurse_id": nurse_id,
        "status": "in_nursing_review"
    })
    
    # Approved by this nurse, awaiting payment
    awaiting_payment = await find_many("requests", {
        "nurse_id": nurse_id,
        "status": "approved_by_nursing_pending_payment"
    })
    
    # Completed
    completed = await find_many("requests", {
        "nurse_id": nurse_id,
        "status": {"in": ["signed", "delivered", "completed"]}
    })
    
    return {
        "pending": pending,
        "analyzing": analyzing,
        "awaiting_payment": awaiting_payment,
        "completed": completed[:20]
    }


@router.post("/accept/{request_id}")
async def nursing_accept(request: Request, request_id: str, token: str = None):
    """Enfermeiro aceita um exame para triagem"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "nurse":
        raise HTTPException(status_code=403, detail="Apenas enfermeiros podem aceitar exames")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("request_type") != "exam":
        raise HTTPException(status_code=400, detail="Apenas exames podem ser triados pela enfermagem")
    
    if req.get("nurse_id") and req.get("nurse_id") != user["id"]:
        raise HTTPException(status_code=400, detail="Exame já atribuído a outro enfermeiro")
    
    await update_one("requests", {"id": request_id}, {
        "nurse_id": user["id"],
        "nurse_name": user.get("name"),
        "status": "in_nursing_review",
        "assigned_at": now_iso(),
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "exam_accepted",
        {"nurse_name": user.get("name"), "request_id": request_id}
    )
    
    return {"message": "Exame aceito para triagem"}


@router.post("/approve/{request_id}")
async def nursing_approve(request: Request, request_id: str, data: NursingApprovalRequest, token: str = None):
    """Enfermeiro aprova o exame"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "nurse":
        raise HTTPException(status_code=403, detail="Apenas enfermeiros podem aprovar exames")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("nurse_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a este exame")
    
    update_data = {
        "status": "approved_by_nursing_pending_payment",
        "price": data.price,
        "approved_at": now_iso(),
        "approved_by": "nurse",
        "updated_at": now_iso()
    }
    
    if data.exam_type:
        update_data["exam_type"] = data.exam_type
    if data.exams:
        update_data["exams"] = data.exams
    if data.notes:
        update_data["notes"] = data.notes
    
    await update_one("requests", {"id": request_id}, update_data)
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "exam_approved",
        {"request_id": request_id, "price": data.price}
    )
    
    return {"message": "Exame aprovado com sucesso"}


@router.post("/reject/{request_id}")
async def nursing_reject(request: Request, request_id: str, data: NursingRejectionRequest, token: str = None):
    """Enfermeiro rejeita o exame"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "nurse":
        raise HTTPException(status_code=403, detail="Apenas enfermeiros podem rejeitar exames")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("nurse_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a este exame")
    
    await update_one("requests", {"id": request_id}, {
        "status": "rejected",
        "rejection_reason": data.reason,
        "notes": data.notes,
        "updated_at": now_iso()
    })
    
    # Notify patient
    await notify_user(
        insert_one, req["patient_id"], "exam_rejected",
        {"request_id": request_id, "reason": data.reason}
    )
    
    return {"message": "Exame rejeitado"}


@router.post("/forward-to-doctor/{request_id}")
async def nursing_forward_to_doctor(request: Request, request_id: str, data: NursingForwardRequest, token: str = None):
    """Enfermeiro encaminha exame para médico"""
    user = await get_current_user(token, request)
    
    if user.get("role") != "nurse":
        raise HTTPException(status_code=403, detail="Apenas enfermeiros podem encaminhar exames")
    
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    if req.get("nurse_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Você não está atribuído a este exame")
    
    await update_one("requests", {"id": request_id}, {
        "status": "in_medical_review",
        "notes": data.notes or f"Encaminhado pela enfermagem: {data.reason or 'Avaliação médica necessária'}",
        "updated_at": now_iso()
    })
    
    # Notify available doctors
    await notify_available_doctors(
        insert_one, find_many, "exam_forwarded",
        {"request_id": request_id, "nurse_name": user.get("name")}
    )
    
    return {"message": "Exame encaminhado para avaliação médica"}
