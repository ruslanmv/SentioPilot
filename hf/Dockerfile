# Build React with Node, then serve static files and the Python API together.
FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY web/package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install --no-audit --no-fund; fi
COPY web/ ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HOME=/home/user PATH=/home/user/.local/bin:$PATH \
    SENTIO_HF_MODE=private SENTIO_WEB_DIST=/app/web/dist \
    OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
RUN useradd -m -u 1000 user
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ ./src/
# CPU-friendly lexical backend included; optional local semantic extra is configurable.
ARG INSTALL_SEMANTIC=0
RUN if [ "$INSTALL_SEMANTIC" = "1" ]; then pip install --no-cache-dir '.[web,semantic]'; else pip install --no-cache-dir '.[web]'; fi
COPY --from=frontend /build/dist /app/web/dist
COPY hf_start.py deployment-mode.txt /app/
RUN mkdir -p /home/user/results && chown -R user:user /home/user/results /app
USER user
EXPOSE 7860
CMD ["python","/app/hf_start.py"]
