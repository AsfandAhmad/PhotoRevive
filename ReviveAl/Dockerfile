# PhotoRevive web app. Model weights are not in the image: mount them at /app/checkpoints (see docs/WEB_APP.md).
FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PHOTOREVIVE_LOG_DIR=/tmp/logs PHOTOREVIVE_DATA_DIR=/data
WORKDIR /app
# CPU build of PyTorch. For an NVIDIA GPU: --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu124
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir torch==2.6.0 torchvision==0.21.0 --index-url $TORCH_INDEX
COPY requirements-docker.txt ./
RUN pip install --no-cache-dir -r requirements-docker.txt
COPY src/ src/
COPY api/ api/
COPY third_party/ third_party/
COPY scripts/download_pretrained.py scripts/
COPY configs/ configs/
COPY --from=web /web/dist web/dist
RUN useradd --uid 1000 app && mkdir -p /data checkpoints && chown app /data checkpoints
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"
# One process: jobs and photos live in its memory. No access log, so addresses are not recorded.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
