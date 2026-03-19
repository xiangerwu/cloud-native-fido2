FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# SSL path environment variables (在部署時可透過 volume 或 secrets 掛載到 /app/ssl)
ENV SSL_KEY_PATH=/app/ssl/private.key
ENV SSL_CRT_PATH=/app/ssl/certificate.crt

# Install pip deps
COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install --no-cache-dir -r /app/requirements.txt

# Copy application files (build with context set to the frontend-entrance folder)
COPY . /app


EXPOSE 5000

# Start Flask app with Gunicorn
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:application"]


