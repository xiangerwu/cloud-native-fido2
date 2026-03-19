FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY webauthn-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY webauthn-service/ .
COPY shared/ ../shared

EXPOSE 5002

CMD ["python", "app.py"]
