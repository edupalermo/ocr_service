FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG TESSERACT_VERSION=5.5.1

# --- OS deps + build tools + Python ---
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git \
    build-essential cmake pkg-config \
    libleptonica-dev libpng-dev libjpeg-dev libtiff-dev zlib1g-dev \
    libicu-dev libpango1.0-dev libcairo2-dev \
    python3 python3-pip python3-venv \
 && rm -rf /var/lib/apt/lists/*

# --- Build & install Tesseract pinned version ---
RUN git clone --depth 1 --branch ${TESSERACT_VERSION} https://github.com/tesseract-ocr/tesseract.git /tmp/tesseract \
 && cd /tmp/tesseract \
 && mkdir build && cd build \
 && cmake .. \
 && cmake --build . -j"$(nproc)" \
 && cmake --install . \
 && ldconfig \
 && rm -rf /tmp/tesseract

# --- Install tessdata_best (English only) ---
ENV TESSDATA_PREFIX=/usr/local/share/tessdata
RUN mkdir -p ${TESSDATA_PREFIX} \
 && git clone --depth 1 https://github.com/tesseract-ocr/tessdata_best.git /tmp/tessdata_best \
 && cp /tmp/tessdata_best/eng.traineddata ${TESSDATA_PREFIX}/ \
 && rm -rf /tmp/tessdata_best

# --- App & Python deps (venv to avoid PEP 668) ---
WORKDIR /app
COPY requirements.txt /app/requirements.txt

RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir -r /app/requirements.txt

# --- App code ---
COPY app.py /app/app.py

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host=0.0.0.0", "--port=8000"]