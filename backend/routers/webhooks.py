"""
RenoveJá+ - Webhooks Router
Endpoints de webhooks (MercadoPago, etc.)
"""

from fastapi import APIRouter, HTTPException, Request
import hmac
import hashlib

from database import find_one, update_one, insert_one
from utils import now_iso
from notifications_helper import notify_user
from config import MERCADOPAGO_WEBHOOK_SECRET, MERCADOPAGO_ACCESS_TOKEN

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


def verify_mercadopago_signature(request_body: bytes, signature: str, secret: str) -> bool:
    """Verify MercadoPago webhook signature"""
    if not secret:
        return True  # Skip verification if no secret configured
    
    try:
        expected = hmac.new(
            secret.encode(),
            request_body,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)
    except:
        return False


@router.post("/mercadopago")
async def mercadopago_webhook(request: Request):
    """Webhook do MercadoPago para notificações de pagamento"""
    
    # Get signature from header
    signature = request.headers.get("x-signature", "")
    
    # Get body
    body = await request.body()
    
    # Verify signature
    if MERCADOPAGO_WEBHOOK_SECRET:
        if not verify_mercadopago_signature(body, signature, MERCADOPAGO_WEBHOOK_SECRET):
            raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Parse webhook data
    try:
        data = await request.json()
    except:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    action = data.get("action")
    event_type = data.get("type")
    
    # Handle payment events
    if event_type == "payment":
        payment_id = data.get("data", {}).get("id")
        
        if not payment_id:
            return {"status": "ignored", "reason": "no payment id"}
        
        # Get payment details from MercadoPago
        if MERCADOPAGO_ACCESS_TOKEN:
            try:
                import mercadopago
                sdk = mercadopago.SDK(MERCADOPAGO_ACCESS_TOKEN)
                payment_info = sdk.payment().get(payment_id)
                
                if payment_info["status"] == 200:
                    mp_payment = payment_info["response"]
                    status = mp_payment.get("status")
                    
                    # Find our payment by external_id
                    our_payment = await find_one("payments", {"external_id": str(payment_id)})
                    
                    if our_payment and status == "approved":
                        # Update payment status
                        await update_one("payments", {"id": our_payment["id"]}, {
                            "status": "completed",
                            "paid_at": now_iso(),
                            "updated_at": now_iso()
                        })
                        
                        # Update request status
                        req = await find_one("requests", {"id": our_payment["request_id"]})
                        if req:
                            await update_one("requests", {"id": req["id"]}, {
                                "status": "paid",
                                "paid_at": now_iso(),
                                "updated_at": now_iso()
                            })
                            
                            # Notify patient
                            await notify_user(
                                insert_one, our_payment["patient_id"], "payment_confirmed",
                                {"request_id": req["id"]}
                            )
                            
                            # Notify doctor
                            if req.get("doctor_id"):
                                await notify_user(
                                    insert_one, req["doctor_id"], "payment_received",
                                    {"request_id": req["id"], "patient_name": req.get("patient_name")}
                                )
                        
                        return {"status": "processed", "payment_id": payment_id}
                    
            except Exception as e:
                print(f"Error processing MercadoPago webhook: {e}")
    
    return {"status": "received"}


@router.post("/test")
async def test_webhook(request: Request):
    """Webhook de teste"""
    data = await request.json()
    print(f"Test webhook received: {data}")
    return {"status": "received", "data": data}
