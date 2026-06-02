FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY firebase_connect.py .
COPY main.py .
COPY routers/ ./routers/
COPY auth_for_router.py .

ENV FIREBASE_CREDENTIAL_PATH=/etc/firebase/firebase_connect.json

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]