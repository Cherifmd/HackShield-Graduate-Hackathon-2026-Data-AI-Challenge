FROM python:3.13.12-slim
ARG INSTALL_VISION=false
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=/workspace/backend:/workspace
WORKDIR /workspace
RUN apt-get update && apt-get install -y --no-install-recommends libcairo2 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir -r /tmp/requirements.lock
COPY backend/requirements-vision.txt /tmp/requirements-vision.txt
COPY backend/requirements-vision.lock /tmp/requirements-vision.lock
RUN if [ "$INSTALL_VISION" = "true" ]; then apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir -r /tmp/requirements-vision.lock; fi
ARG INSTALL_AUDIO=false
COPY backend/requirements-audio.lock /tmp/requirements-audio.lock
RUN if [ "$INSTALL_AUDIO" = "true" ]; then pip install --no-cache-dir -r /tmp/requirements-audio.lock; fi
ARG INSTALL_OCR_CLIENT=false
RUN if [ "$INSTALL_OCR_CLIENT" = "true" ]; then pip install --no-cache-dir pypdfium2==5.15.2; fi
COPY backend backend
COPY config config
COPY contracts contracts
COPY data/sample-claim data/sample-claim
COPY data/synthetic-dataset data/synthetic-dataset
COPY ml/__init__.py ml/convert_via.py ml/
COPY ml/train_yolo.ipynb ml/
COPY pytest.ini .
RUN useradd -u 10001 -m vericlaim && mkdir -p /storage/raw /results && chown -R vericlaim /storage /results
USER vericlaim
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=3)"
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--workers","1"]
