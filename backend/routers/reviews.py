"""
RenoveJá+ - Reviews Router
Endpoints de avaliações de médicos
"""

from fastapi import APIRouter, HTTPException, Request

from models import ReviewCreate
from database import find_one, find_many, insert_one, update_one
from utils import get_current_user, generate_uuid, now_iso

router = APIRouter(prefix="/reviews", tags=["Avaliações"])


@router.post("/{request_id}")
async def submit_review(request: Request, request_id: str, data: ReviewCreate, token: str = None):
    """Enviar avaliação de um atendimento"""
    user = await get_current_user(token, request)
    
    # Get request
    req = await find_one("requests", {"id": request_id})
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    
    # Verify ownership
    if req.get("patient_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Apenas o paciente pode avaliar")
    
    # Verify request is completed
    if req.get("status") not in ["signed", "delivered", "completed"]:
        raise HTTPException(status_code=400, detail="Solicitação precisa estar concluída para ser avaliada")
    
    # Check if already reviewed
    existing = await find_one("reviews", {"request_id": request_id})
    if existing:
        raise HTTPException(status_code=400, detail="Esta solicitação já foi avaliada")
    
    doctor_id = req.get("doctor_id")
    if not doctor_id:
        raise HTTPException(status_code=400, detail="Solicitação não tem médico atribuído")
    
    review_id = generate_uuid()
    review_data = {
        "id": review_id,
        "request_id": request_id,
        "patient_id": user["id"],
        "doctor_id": doctor_id,
        "rating": data.rating,
        "tags": data.tags,
        "comment": data.comment,
        "created_at": now_iso()
    }
    
    await insert_one("reviews", review_data)
    
    # Update doctor rating
    doctor_reviews = await find_many("reviews", {"doctor_id": doctor_id})
    if doctor_reviews:
        avg_rating = sum(r.get("rating", 0) for r in doctor_reviews) / len(doctor_reviews)
        await update_one("doctor_profiles", {"user_id": doctor_id}, {
            "rating": round(avg_rating, 2),
            "total_consultations": len(doctor_reviews),
            "updated_at": now_iso()
        })
    
    return {"message": "Avaliação enviada com sucesso", "review": review_data}


@router.get("/doctor/{doctor_id}")
async def get_doctor_reviews(doctor_id: str):
    """Obter avaliações de um médico"""
    reviews = await find_many("reviews", {"doctor_id": doctor_id}, order="created_at.desc", limit=50)
    
    # Calculate stats
    if reviews:
        avg_rating = sum(r.get("rating", 0) for r in reviews) / len(reviews)
        rating_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for r in reviews:
            rating = r.get("rating", 0)
            if rating in rating_counts:
                rating_counts[rating] += 1
    else:
        avg_rating = 0
        rating_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    
    # Get most common tags
    all_tags = []
    for r in reviews:
        if r.get("tags"):
            all_tags.extend(r["tags"])
    
    tag_counts = {}
    for tag in all_tags:
        tag_counts[tag] = tag_counts.get(tag, 0) + 1
    
    top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    return {
        "doctor_id": doctor_id,
        "total_reviews": len(reviews),
        "average_rating": round(avg_rating, 2),
        "rating_distribution": rating_counts,
        "top_tags": [{"tag": t[0], "count": t[1]} for t in top_tags],
        "reviews": reviews
    }
