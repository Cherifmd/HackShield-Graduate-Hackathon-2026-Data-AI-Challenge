FROM python:3.13.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True HOME=/tmp
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 && rm -rf /var/lib/apt/lists/*
COPY ocr/requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir -r /tmp/requirements.lock
COPY ocr/server.py /app/server.py
COPY config/ocr-models.json /app/ocr-models.json
RUN useradd -u 10002 -m ocr
USER ocr
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health',timeout=3)"
CMD ["uvicorn","server:app","--host","0.0.0.0","--port","8001","--workers","1","--no-access-log"]
