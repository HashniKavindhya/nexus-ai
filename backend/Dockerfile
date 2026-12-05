FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/model_cache

# Keep CPU PyTorch independent of application requirements and retain wheels
# in the builder cache when a registry download has to be retried.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --timeout 120 --retries 5 torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --timeout 120 --retries 5 -r requirements.txt

COPY . .

EXPOSE 8082

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8082"]