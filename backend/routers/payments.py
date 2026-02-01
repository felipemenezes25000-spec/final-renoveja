"""
RenoveJá+ - Payments Router
Endpoints de pagamentos PIX e confirmação
"""

from fastapi import APIRouter, HTTPException, Request
import base64

from models import PaymentCreate
from database import find_one, find_many, insert_one, update_one
from utils import get_current_user, generate_uuid, now_iso, generate_pix_code
from notifications_helper import notify_user
from config import MERCADOPAGO_ENABLED, MERCADOPAGO_ACCESS_TOKEN

router = APIRouter(prefix="/payments", tags=["Pagamentos"])


def generate_qr_code_base64(pix_code: str) -> str:
    """Generate a simple QR code placeholder (in production, use a real QR library)"""
    # This is a placeholder - in production, use qrcode library
    return f"data:image/png;base64,{base64.b64encode(pix_code.encode()).decode()}"


@router.post("")
async def create_payment(request: Request, data: PaymentCreate, token: str = None):
    """Criar pagamento PIX"""
    user = await get_current_user(token, request)
    
    # Get request
    req = await find_one("requests", {"id": data.request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # Verify ownership
    if req.get("patient_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    # Check if already paid
    if req.get("status") == "paid":
        raise HTTPException(status_code=400, detail="Solicitação já foi paga")
    
    # Check for existing pending payment
    existing_payment = await find_one("payments", {
        "request_id": data.request_id,
        "status": "pending"
    })
    if existing_payment:
        return existing_payment
    
    payment_id = generate_uuid()
    pix_code = generate_pix_code()
    
    payment_data = {
        "id": payment_id,
        "request_id": data.request_id,
        "patient_id": user["id"],
        "amount": data.amount,
        "method": data.method,
        "status": "pending",
        "pix_code": pix_code,
        "qr_code_base64": generate_qr_code_base64(pix_code),
        "is_real_payment": MERCADOPAGO_ENABLED,
        "created_at": now_iso()
    }
    
    # If MercadoPago is configured, create real payment
    if MERCADOPAGO_ENABLED and data.method == "pix":
        try:
            import mercadopago
            sdk = mercadopago.SDK(MERCADOPAGO_ACCESS_TOKEN)
            
            payment_mp = {
                "transaction_amount": float(data.amount),
                "description": f"RenoveJá - Solicitação {data.request_id[:8]}",
                "payment_method_id": "pix",
                "payer": {
                    "email": user.get("email", "cliente@renoveja.com.br")
                }
            }
            
            result = sdk.payment().create(payment_mp)
            
            if result["status"] == 201:
                mp_response = result["response"]
                payment_data["external_id"] = str(mp_response.get("id"))
                payment_data["pix_code"] = mp_response.get("point_of_interaction", {}).get("transaction_data", {}).get("qr_code", pix_code)
                payment_data["qr_code_base64"] = mp_response.get("point_of_interaction", {}).get("transaction_data", {}).get("qr_code_base64", "")
                payment_data["ticket_url"] = mp_response.get("point_of_interaction", {}).get("transaction_data", {}).get("ticket_url", "")
        except Exception as e:
            # Fallback to simulated payment
            print(f"MercadoPago error: {e}")
            payment_data["is_real_payment"] = False
    
    await insert_one("payments", payment_data)
    
    return payment_data


@router.get("/{payment_id}")
async def get_payment(request: Request, payment_id: str, token: str = None):
    """Obter detalhes do pagamento"""
    user = await get_current_user(token, request)
    
    payment = await find_one("payments", {"id": payment_id})
    if not payment:
        raise HTTPException(status_code=404, detail="Pagamento não encontrado")
    
    # Verify ownership
    if payment.get("patient_id") != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    return payment


@router.post("/{payment_id}/confirm")
async def confirm_payment(request: Request, payment_id: str, token: str = None):
    """Confirmar pagamento (simulado ou manual)"""
    user = await get_current_user(token, request)
    
    payment = await find_one("payments", {"id": payment_id})
    if not payment:
        raise HTTPException(status_code=404, detail="Pagamento não encontrado")
    
    # Verify ownership or admin
    if payment.get("patient_id") != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Acesso negado")
    
    if payment.get("status") == "completed":
        return {"message": "Pagamento já confirmado", "payment": payment}
    
    # Update payment
    await update_one("payments", {"id": payment_id}, {
        "status": "completed",
        "paid_at": now_iso(),
        "updated_at": now_iso()
    })
    
    # Update request
    req = await find_one("requests", {"id": payment["request_id"]})
    if req:
        new_status = "paid"
        # If already approved, keep as approved
        if req.get("status") == "approved_pending_payment":
            new_status = "paid"
        
        await update_one("requests", {"id": payment["request_id"]}, {
            "status": new_status,
            "paid_at": now_iso(),
            "updated_at": now_iso()
        })
        
        # Notify patient
        await notify_user(
            insert_one, payment["patient_id"], "payment_confirmed",
            {"request_id": payment["request_id"]}
        )
        
        # Notify doctor if assigned
        if req.get("doctor_id"):
            await notify_user(
                insert_one, req["doctor_id"], "payment_received",
                {"request_id": payment["request_id"], "patient_name": req.get("patient_name")}
            )
    
    return {"message": "Pagamento confirmado com sucesso"}


@router.get("")
async def get_payments(request: Request, token: str = None):
    """Listar pagamentos do usuário"""
    user = await get_current_user(token, request)
    
    if user.get("role") == "admin":
        payments = await find_many("payments")
    else:
        payments = await find_many("payments", {"patient_id": user["id"]})
    
    return payments
