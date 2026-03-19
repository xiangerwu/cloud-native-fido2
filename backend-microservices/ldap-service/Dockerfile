FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY ldap-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ldap-service/ .

EXPOSE 5004

CMD ["python", "app.py"]
