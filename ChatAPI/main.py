from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, UploadFile, File, Depends,HTTPException
from langchain_core.messages import HumanMessage
from pydantic import BaseModel
from graph import graph
import uuid
import os
from openai import OpenAI
from auth_for_router import verify_token


load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class SendPrompt(BaseModel):
    sender_id:str
    prompt:str


app=FastAPI()

chatbot_router=APIRouter(prefix="/chatbot")


@app.get("/")
def healthcheck():
    return {"status":True}


@chatbot_router.post("/send_prompt")
async def send_prompt(request:SendPrompt,user=Depends(verify_token)):
    if user["uid"] != request.sender_id:
        raise HTTPException(status_code=403, detail="Yetkisiz işlem")
    try:
        result=graph.invoke({  # buradaki result aslında tüm state
            "messages": [HumanMessage(content=request.prompt)],
            "final_response": None
        })
        #print(result["final_response"])
        #print(result["used_tools"])
        return result["final_response"]

    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail=f"Firestore hatası: {str(e)}")


@chatbot_router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    # Her istek için unique dosya adı
    ext = file.filename.split(".")[-1]
    temp_path = f"temp_{uuid.uuid4()}.{ext}"

    contents = await file.read()
    with open(temp_path, "wb") as f:
        f.write(contents)

    try:
        with open(temp_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe",
                file=audio_file
            )
    finally:
        os.remove(temp_path)  #  hata olsa bile siler

    return {"text": transcription.text}

app.include_router(chatbot_router)