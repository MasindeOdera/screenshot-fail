# FastAPI service container.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps (for Pillow etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libjpeg-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000

# Data dir is mounted from compose
RUN mkdir -p /data/uploads /data/outputs

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
