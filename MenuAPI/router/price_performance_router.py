import uuid
from datetime import datetime, timezone
from   fastapi import HTTPException

from fastapi import APIRouter
from fastapi.params import Depends
from google.cloud.firestore_v1 import Increment
from pydantic import BaseModel
from firebase_connect import db
from auth_for_router import verify_token


class Price_performance(BaseModel):
    sender_id:str
    menu_id:str
    price_performance_value:float

price_performance_router=APIRouter(prefix="/menu-api")

@price_performance_router.get("/")
def healthcheck():
    return {"status":True}


@price_performance_router.post("/send_price_performance")
def send_price_performance(request: Price_performance,user=Depends(verify_token)):
    if user["uid"] != request.sender_id:
        raise HTTPException(status_code=403, detail="Yetkisiz işlem")
    try:
        if request.price_performance_value > 10.0 or request.price_performance_value < 0.0:
            return {"status": False}

        docs = db.collection("Menu_price_performance") \
            .where("sender_id", "==", request.sender_id) \
            .where("menu_id", "==", request.menu_id) \
            .get()

        batch = db.batch()

        if len(docs) == 0:
            # Sıfırdan oluşturuyor
            price_performance_id = str(uuid.uuid4())
            price_performance_ref = db.collection("Menu_price_performance").document(price_performance_id)
            batch.set(price_performance_ref, {
                "price_performance_id": price_performance_id,
                "sender_id": request.sender_id,
                "menu_id": request.menu_id,
                "price_performance_value": request.price_performance_value,
                "created_date": datetime.now(timezone.utc),
                "calculate": False
            })

        else:
            data = docs[0].to_dict()
            price_performance_id = data["price_performance_id"]  #  her zaman tanımlı
            flag_calculate = data["calculate"]
            price_performance_ref = db.collection("Menu_price_performance").document(price_performance_id)

            if flag_calculate == True:
                # True → False geçişi, Business'tan düş
                business_menu_ref = db.collection("Business_Menu").document(data["menu_id"])
                batch.update(business_menu_ref, {
                    "count_price_performance": Increment(-1),
                    "total_price_performance": Increment(-data["price_performance_value"])
                })
                batch.update(price_performance_ref, {
                    "price_performance_value": request.price_performance_value,
                    "created_date": datetime.now(timezone.utc),
                    "calculate": False
                })

            else:
                # False → False geçişi, sadece star_value güncelle
                batch.update(price_performance_ref, {
                    "price_performance_value": request.price_performance_value,
                    "created_date": datetime.now(timezone.utc),
                    "calculate": False
                })

        batch.commit()  #  hepsi atomik

        return {"status": True, "price_performance_id": price_performance_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")












