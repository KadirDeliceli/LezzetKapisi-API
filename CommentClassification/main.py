from pydantic import BaseModel
from fastapi import FastAPI, APIRouter
from inference_nlp import predict
from Labels import LABELS
from logger import logger


class TextRequest(BaseModel):
    text: str

app=FastAPI()

router=APIRouter(prefix="/nlp")



@app.get("/")
def health_check():
    return{"status":"HealthCheck başarılı"}

@router.post("/classify_comment")
def comment_classification(request:TextRequest):
    try:

        result = predict(request.text)
        label_list = calculate_output(result)
        if len(label_list)==0:
            logger.info(f" {request.text} | cls: {[7]}")
            return {
                "labels":[7]
            }
        logger.info(f" {request.text} | cls: {label_list}")
        return {
            "labels": label_list,
        }
    except Exception as e:
        logger.error(f" {request.text}  | {str(e) }")
        return {
            "error":str(e)
        }



def calculate_output(result):
    label_list=list()
    for index, prob in enumerate(result):
        if prob > 0.5:
            label_list.append(index)
    return label_list

app.include_router(router)