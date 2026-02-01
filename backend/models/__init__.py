"""
RenoveJá+ - Pydantic Models
Modelos de request/response para a API
"""

from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal
from datetime import datetime


class BaseModelForbidExtra(BaseModel):
    """Base model that forbids extra fields to prevent mass assignment"""
    class Config:
        extra = "forbid"


# ============== AUTH MODELS ==============

class UserCreate(BaseModelForbidExtra):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    phone: Optional[str] = None
    cpf: Optional[str] = None
    role: Literal["patient", "doctor", "admin", "nurse"] = "patient"


class UserLogin(BaseModelForbidExtra):
    email: EmailStr
    password: str


class DoctorRegister(BaseModelForbidExtra):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    phone: Optional[str] = None
    cpf: Optional[str] = None
    crm: str = Field(..., min_length=4, max_length=10)
    crm_state: str = Field(..., min_length=2, max_length=2)
    specialty: str = Field(..., min_length=2, max_length=50)


class NurseRegister(BaseModelForbidExtra):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    phone: Optional[str] = None
    cpf: Optional[str] = None
    coren: str = Field(..., min_length=5, max_length=15)
    coren_state: str = Field(..., min_length=2, max_length=2)
    specialty: Optional[str] = "Enfermagem Geral"


class Token(BaseModelForbidExtra):
    access_token: str
    token_type: str = "bearer"
    user: dict


class GoogleAuthRequest(BaseModelForbidExtra):
    id_token: str


# ============== PROFILE MODELS ==============

class ProfileUpdate(BaseModelForbidExtra):
    name: Optional[str] = None
    phone: Optional[str] = None
    cpf: Optional[str] = None
    birth_date: Optional[str] = None
    avatar_url: Optional[str] = None
    address: Optional[dict] = None


class PushTokenUpdate(BaseModelForbidExtra):
    push_token: str


# ============== REQUEST MODELS ==============

class PrescriptionRequestCreate(BaseModelForbidExtra):
    prescription_type: Literal["simple", "controlled", "blue"]
    medications: Optional[List[dict]] = None
    prescription_images: Optional[List[str]] = None
    image_base64: Optional[str] = None
    notes: Optional[str] = None


class ExamRequestCreate(BaseModelForbidExtra):
    description: Optional[str] = None
    exam_images: Optional[List[str]] = None
    notes: Optional[str] = None
    exam_type: Optional[str] = None
    exams: Optional[List[str]] = None


class ConsultationRequestCreate(BaseModelForbidExtra):
    specialty: str
    duration: int = 30
    scheduled_at: Optional[str] = None
    schedule_type: Literal["immediate", "scheduled"] = "immediate"
    notes: Optional[str] = None


class RequestUpdate(BaseModelForbidExtra):
    status: Optional[str] = None
    doctor_id: Optional[str] = None
    doctor_name: Optional[str] = None
    notes: Optional[str] = None
    medications: Optional[List[dict]] = None
    exams: Optional[List[str]] = None
    ai_validated: Optional[bool] = None
    ai_validated_at: Optional[str] = None


# ============== DOCTOR/NURSE ACTION MODELS ==============

class DoctorApprovalRequest(BaseModelForbidExtra):
    price: Optional[float] = None
    notes: Optional[str] = None


class DoctorRejectionRequest(BaseModelForbidExtra):
    reason: str = Field(..., min_length=5, max_length=500)
    notes: Optional[str] = None


class NursingApprovalRequest(BaseModelForbidExtra):
    price: float = Field(..., gt=0)
    exam_type: Optional[str] = None
    exams: Optional[List[str]] = None
    notes: Optional[str] = None


class NursingRejectionRequest(BaseModelForbidExtra):
    reason: str = Field(..., min_length=5, max_length=500)
    notes: Optional[str] = None


class NursingForwardRequest(BaseModelForbidExtra):
    reason: Optional[str] = None
    notes: Optional[str] = None


# ============== PAYMENT MODELS ==============

class PaymentCreate(BaseModelForbidExtra):
    request_id: str
    amount: float = Field(..., gt=0)
    method: Literal["pix", "credit_card", "debit_card"] = "pix"


class PaymentConfirm(BaseModelForbidExtra):
    payment_id: Optional[str] = None


# ============== CHAT MODELS ==============

class MessageCreate(BaseModelForbidExtra):
    request_id: str
    message: str = Field(..., min_length=1, max_length=2000)


# ============== VIDEO MODELS ==============

class VideoRoomCreate(BaseModelForbidExtra):
    request_id: str
    room_name: Optional[str] = None


# ============== REVIEW MODELS ==============

class ReviewCreate(BaseModelForbidExtra):
    rating: int = Field(..., ge=1, le=5)
    tags: Optional[List[str]] = None
    comment: Optional[str] = Field(None, max_length=1000)


# ============== ADMIN MODELS ==============

class UserStatusUpdate(BaseModelForbidExtra):
    active: bool


class UserRoleUpdate(BaseModelForbidExtra):
    role: Literal["patient", "doctor", "admin", "nurse"]


# ============== AI MODELS ==============

class AIDocumentAnalyzeRequest(BaseModelForbidExtra):
    request_id: Optional[str] = None
    image_data: str
    document_type: Optional[Literal["prescription", "exam", "generic"]] = "generic"


# ============== QUEUE MODELS ==============

class QueueAssignRequest(BaseModelForbidExtra):
    doctor_id: Optional[str] = None
