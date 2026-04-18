# GPU worker container.
#
# We use NVIDIA's CUDA runtime image because Wan (and diffusion video models
# in general) need a matched CUDA/torch stack. The compose file mounts
# ~/.cache/huggingface so downloaded weights persist between runs.

FROM nvidia/cuda:12.1.1-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3.11 python3-pip python3.11-venv \
        ffmpeg git curl ca-certificates \
        libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN ln -sf /usr/bin/python3.11 /usr/bin/python && \
    ln -sf /usr/bin/python3.11 /usr/bin/python3

WORKDIR /app

# Install a CUDA-12.1 matched torch wheel BEFORE installing the rest, so pip
# does not pull CPU-only torch as a transitive dep.
RUN python -m pip install --upgrade pip && \
    python -m pip install --extra-index-url https://download.pytorch.org/whl/cu121 \
        torch==2.4.1 torchvision==0.19.1

COPY requirements.txt ./
RUN python -m pip install -r requirements.txt

COPY app ./app

# Hugging Face cache location (mounted from host in compose)
ENV HF_HOME=/root/.cache/huggingface

CMD ["python", "-m", "app.worker"]
