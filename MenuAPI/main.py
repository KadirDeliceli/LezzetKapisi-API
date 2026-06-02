from fastapi import FastAPI

from router.message_router import comment_router
from router.price_performance_router import price_performance_router
from router.star_router import star_router
app=FastAPI()

@app.get("/")
def health_check():
    return {"status":True}

app.include_router(comment_router)
app.include_router(star_router)
app.include_router(price_performance_router)