from firebase_admin import auth
from fastapi import Header, HTTPException

def verify_token(authorization: str = Header(...)):
    try:
        token = authorization.replace("Bearer ", "")
        decoded = auth.verify_id_token(token) #Firebasenin decode ettigi bir dict döndürüryor.Burada bana sadece uid'si lazım kullanıcının.
        return decoded
    except Exception:
        raise HTTPException(status_code=401, detail="Geçersiz veya süresi dolmuş token")