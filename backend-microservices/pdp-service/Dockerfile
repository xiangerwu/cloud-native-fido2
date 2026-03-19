FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# SSL path environment variables (在部署時可透過 volume 或 secrets 掛載到 /app/ssl)
ENV SSL_KEY_PATH=/app/ssl/private.key
ENV SSL_CRT_PATH=/app/ssl/certificate.crt

# Install dependencies
COPY pdp-service/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install --no-cache-dir -r ./requirements.txt

# Copy application
COPY pdp-service/ /app/

EXPOSE 1919

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:1919", "app:application"]
