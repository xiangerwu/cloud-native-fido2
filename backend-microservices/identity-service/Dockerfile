FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY identity-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY identity-service/ .
COPY shared/ ../shared

EXPOSE 5001

CMD ["python", "app.py"]
