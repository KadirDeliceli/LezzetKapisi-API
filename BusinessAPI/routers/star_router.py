import uuid
from datetime import datetime, timezone
from   fastapi import HTTPException

from fastapi import APIRouter
from fastapi.params import Depends
from google.cloud.firestore_v1 import Increment
from pydantic import BaseModel
from firebase_connect import db
from auth_for_router import verify_token


class Star(BaseModel):
    sender_id:str
    business_id:str
    star_value:float

star_router=APIRouter(prefix="/business-api")

@star_router.get("/")
def healthcheck():
    return {"status":True}


@star_router.post("/send_star")
def send_star(request: Star,user=Depends(verify_token)):
    if user["uid"] != request.sender_id:
        raise HTTPException(status_code=403, detail="Yetkisiz işlem")
    try:
        if request.star_value > 5.0 or request.star_value < 0.0:
            return {"status": False}

        docs = db.collection("Business_stars") \
            .where("sender_id", "==", request.sender_id) \
            .where("business_id", "==", request.business_id) \
            .get()

        batch = db.batch()

        if len(docs) == 0:
            # Sıfırdan oluşturuyor
            star_id = str(uuid.uuid4())
            star_ref = db.collection("Business_stars").document(star_id)
            batch.set(star_ref, {
                "star_id": star_id,
                "sender_id": request.sender_id,
                "business_id": request.business_id,
                "star_value": request.star_value,
                "created_date": datetime.now(timezone.utc),
                "calculate": False
            })

        else:
            data = docs[0].to_dict()
            star_id = data["star_id"]  #  her zaman tanımlı
            flag_calculate = data["calculate"]
            star_ref = db.collection("Business_stars").document(star_id)

            if flag_calculate == True:
                # True → False geçişi, Business'tan düş
                business_ref = db.collection("Business").document(data["business_id"])
                batch.update(business_ref, {
                    "count_star": Increment(-1),
                    "total_star": Increment(-data["star_value"])
                })
                batch.update(star_ref, {
                    "star_value": request.star_value,
                    "created_date": datetime.now(timezone.utc),
                    "calculate": False
                })

            else:
                # False → False geçişi, sadece star_value güncelle
                batch.update(star_ref, {
                    "star_value": request.star_value,
                    "created_date": datetime.now(timezone.utc),
                    "calculate": False
                })

        batch.commit()  #  hepsi atomik

        return {"status": True, "star_id": star_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")












