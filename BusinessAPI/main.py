from fastapi import FastAPI,HTTPException
from routers.message_router import  comment_router
from routers.star_router import star_router

app=FastAPI()

@app.get("/")
def health_check():
    return {"status":True}





app.include_router(comment_router)
app.include_router(star_router)





