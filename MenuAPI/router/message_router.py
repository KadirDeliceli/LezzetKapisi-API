import uuid
import warnings
from datetime import datetime, timezone

from fastapi import APIRouter, Depends,HTTPException
from google.cloud.firestore_v1 import Increment
from pydantic import BaseModel
from auth_for_router import verify_token
from firebase_connect import db

warnings.filterwarnings("ignore")

class SendComment(BaseModel):
    sender_id: str
    menu_id: str
    comment: str


class DeleteComment(BaseModel):
    comment_id:str
    sender_id:str


comment_router=APIRouter(prefix="/menu-api")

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

        comment_ref = db.collection("Menu_comments").document(comment_id)
        batch.set(comment_ref, {
            "comment_id": comment_id,
            "sender_id": request.sender_id,
            "menu_id": request.menu_id,
            "comment": request.comment,
            "created_date": datetime.now(timezone.utc),
            "classified": False
        })

        menu_ref = db.collection("Business_Menu").document(request.menu_id)
        batch.update(menu_ref, {
            "count_command": Increment(1)  #Bunun ismini değiştir daha sonra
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
        comment_ref = db.collection("Menu_comments").document(request.comment_id)
        comment_doc = comment_ref.get()

        if not comment_doc.exists:
            raise HTTPException(status_code=404, detail="Yorum bulunamadı")

        if comment_doc.get("sender_id") != user["uid"]:
            raise HTTPException(status_code=403, detail="Bu yorumu silme yetkiniz yok")

        menu_id = comment_doc.get("menu_id")
        comment_label=comment_doc.get("labels")  # kötü-iyi-belirsiz
        comment_calculate=comment_doc.get("classified")

        # Menuyu aldık burada
        menu_ref=db.collection("Business_Menu").document(menu_id)
        menu_doc=menu_ref.get()

        menu_label=menu_doc.get("menu_statistic")



        flag=True
        if comment_calculate:
            for label in comment_label:
                if flag==True and label<6 :
                    flag=False
                    menu_label[0]=menu_label[0]-1

                elif label==6:
                    menu_label[1]=menu_label[1]-1

                else: #Belirsiz durumu
                    menu_label[2]=menu_label[2] - 1




        batch = db.batch()
        batch.delete(comment_ref)
        batch.update(
            db.collection("Business_Menu").document(menu_id),
            {"count_command": Increment(-1),
             "menu_statistic":menu_label
             }
        )

        batch.commit()

        return {"status": True}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")


