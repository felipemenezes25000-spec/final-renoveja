"""
RenoveJá+ - AI Router
Endpoints de análise de documentos médicos com IA
"""

from fastapi import APIRouter, HTTPException, Request

from models import AIDocumentAnalyzeRequest
from database import find_one, update_one
from utils import get_current_user, now_iso
from config import OPENAI_ENABLED

router = APIRouter(prefix="/ai", tags=["IA"])


@router.post("/analyze-document")
async def analyze_document(request: Request, data: AIDocumentAnalyzeRequest, token: str = None):
    """Analisar documento médico com IA"""
    user = await get_current_user(token, request)
    
    if not OPENAI_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Análise por IA não disponível. Configure OPENAI_API_KEY."
        )
    
    try:
        from ai_medical_analyzer import analyze_medical_document
        
        result = await analyze_medical_document(
            image_data=data.image_data,
            document_type=data.document_type or "generic"
        )
        
        # If request_id provided, update the request
        if data.request_id:
            await update_one("requests", {"id": data.request_id}, {
                "ai_validated": True,
                "ai_validated_at": now_iso(),
                "ai_analysis": result,
                "updated_at": now_iso()
            })
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na análise: {str(e)}")


@router.post("/analyze-prescription")
async def analyze_prescription(request: Request, data: AIDocumentAnalyzeRequest, token: str = None):
    """Analisar receita/prescrição com IA"""
    user = await get_current_user(token, request)
    
    if not OPENAI_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Análise por IA não disponível. Configure OPENAI_API_KEY."
        )
    
    try:
        from ai_medical_analyzer import analyze_medical_document
        
        result = await analyze_medical_document(
            image_data=data.image_data,
            document_type="prescription"
        )
        
        # If request_id provided, update the request with extracted medications
        if data.request_id:
            update_data = {
                "ai_validated": True,
                "ai_validated_at": now_iso(),
                "updated_at": now_iso()
            }
            
            if result.get("medications"):
                update_data["medications"] = result["medications"]
            
            await update_one("requests", {"id": data.request_id}, update_data)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na análise: {str(e)}")


@router.post("/analyze-exam")
async def analyze_exam(request: Request, data: AIDocumentAnalyzeRequest, token: str = None):
    """Analisar pedido de exame com IA"""
    user = await get_current_user(token, request)
    
    if not OPENAI_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Análise por IA não disponível. Configure OPENAI_API_KEY."
        )
    
    try:
        from ai_medical_analyzer import analyze_medical_document
        
        result = await analyze_medical_document(
            image_data=data.image_data,
            document_type="exam"
        )
        
        # If request_id provided, update the request with extracted exams
        if data.request_id:
            update_data = {
                "ai_validated": True,
                "ai_validated_at": now_iso(),
                "updated_at": now_iso()
            }
            
            if result.get("exams"):
                update_data["exams"] = result["exams"]
            
            await update_one("requests", {"id": data.request_id}, update_data)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na análise: {str(e)}")


@router.post("/prefill-prescription")
async def prefill_prescription(request: Request, image_data: str, request_id: str = None, token: str = None):
    """Pré-preencher dados de prescrição a partir de imagem"""
    user = await get_current_user(token, request)
    
    if not OPENAI_ENABLED:
        return {
            "success": False,
            "message": "IA não configurada",
            "medications": []
        }
    
    try:
        from ai_medical_analyzer import analyze_medical_document
        
        result = await analyze_medical_document(
            image_data=image_data,
            document_type="prescription"
        )
        
        return {
            "success": True,
            "medications": result.get("medications", []),
            "patient_name": result.get("patient_name"),
            "doctor_name": result.get("doctor_name"),
            "date": result.get("date")
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": str(e),
            "medications": []
        }


@router.post("/prefill-exam")
async def prefill_exam(request: Request, image_data: str, request_id: str = None, token: str = None):
    """Pré-preencher dados de exame a partir de imagem"""
    user = await get_current_user(token, request)
    
    if not OPENAI_ENABLED:
        return {
            "success": False,
            "message": "IA não configurada",
            "exams": []
        }
    
    try:
        from ai_medical_analyzer import analyze_medical_document
        
        result = await analyze_medical_document(
            image_data=image_data,
            document_type="exam"
        )
        
        return {
            "success": True,
            "exams": result.get("exams", []),
            "exam_type": result.get("exam_type"),
            "patient_name": result.get("patient_name")
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": str(e),
            "exams": []
        }
