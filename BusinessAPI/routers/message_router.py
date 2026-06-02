from fastapi import APIRouter,HTTPException,Depends
from google.cloud.firestore_v1 import Increment
from pydantic import BaseModel
from firebase_connect import db
import uuid
from datetime import datetime, timezone
from auth_for_router import verify_token

import warnings
warnings.filterwarnings("ignore")

class SendComment(BaseModel): #Bu benim kullanıcıya göndericeğim bilginin bodysi olacak.Comment aslında bu.
    sender_id:str
    business_id:str
    comment:str


class DeleteComment(BaseModel):
    comment_id:str
    sender_id:str


comment_router=APIRouter(prefix="/business-api")

@comment_router.get("/")
def healthcheck():
    return {"status":True}


@comment_router.post("/send_comment")
def send_comment(request: SendComment, user=Depends(verify_token)): #Depends = dependency injection sistemi.Bu fonksiyon çağırılmadan önce bu fonksiyonu çağır diyoruz.
    if user["uid"] != request.sender_id:
        raise HTTPException(status_code=403, detail="Yetkisiz işlem")

    try:
        comment_id = str(uuid.uuid4())
        batch = db.batch()

        comment_ref = db.collection("Business_comments").document(comment_id)
        batch.set(comment_ref, {
            "comment_id": comment_id,
            "sender_id": request.sender_id,
            "business_id": request.business_id,
            "comment": request.comment,
            "created_date": datetime.now(timezone.utc),
            "classified": False
        })

        business_ref = db.collection("Business").document(request.business_id)
        batch.update(business_ref, {
            "count_comments": Increment(1)
        })

        batch.commit()

        return {"status": True, "comment_id": comment_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")


@comment_router.post("/delete_comment")
def delete_comment(request: DeleteComment, user=Depends(verify_token)):
    if user["uid"] != request.sender_id:
        raise HTTPException(status_code=403, detail="Yetkisiz işlem")

    try:
        comment_ref = db.collection("Business_comments").document(request.comment_id)
        comment_doc = comment_ref.get()

        if not comment_doc.exists:
            raise HTTPException(status_code=404, detail="Yorum bulunamadı")

        comment_data = comment_doc.to_dict()

        if comment_data.get("sender_id") != user["uid"]:
            raise HTTPException(status_code=403, detail="Bu yorumu silme yetkiniz yok")

        business_id = comment_data.get("business_id")
        comment_label = comment_data.get("labels")
        comment_calculate = comment_data.get("classified")

        bus_ref = db.collection("Business").document(business_id)
        bus_doc = bus_ref.get()
        bus_data = bus_doc.to_dict() or {}
        bus_label = bus_data.get("labels", [0] * 8)

        if comment_calculate and comment_label:
            for label in comment_label:
                if label == 0:
                    bus_label[0] = bus_label[0] - 1
                elif label == 1:
                    bus_label[1] = bus_label[1] - 1
                elif label == 2:
                    bus_label[2] = bus_label[2] - 1
                elif label == 3:
                    bus_label[3] = bus_label[3] - 1
                elif label == 4:
                    bus_label[4] = bus_label[4] - 1
                elif label == 5:
                    bus_label[5] = bus_label[5] - 1
                elif label == 6:
                    bus_label[6] = bus_label[6] - 1
                else:
                    bus_label[7] = bus_label[7] - 1

        batch = db.batch()
        batch.delete(comment_ref)
        batch.update(
            db.collection("Business").document(business_id),
            {"count_comments": Increment(-1),
             "labels": bus_label
             }
        )
        batch.commit()

        return {"status": True}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")

@comment_router.get("/kenkins")
def kenkins():
    return {"status":"kenkins"}



