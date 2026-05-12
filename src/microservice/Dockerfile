FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir \
    "fastapi>=0.136.1,<0.137.0" \
    "httpx>=0.28.1,<0.29.0" \
    "uvicorn>=0.46.0,<0.47.0" \
    "pyjwt>=2.12.1,<3.0.0" \
    "python-multipart>=0.0.28,<0.0.29"

COPY src/microservice/main.py .

ARG URL
ENV NEXT_URL_5=${URL}

EXPOSE 8005

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]
