FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY token-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY token-service/ .
COPY shared/ ../shared

EXPOSE 5003

CMD ["python", "app.py"]
