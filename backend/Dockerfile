FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
RUN useradd --create-home --uid 1000 user \
    && mkdir -p /app/model_cache \
    && chown -R user:user /app

COPY requirements.txt requirements-model.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements-model.txt

COPY --chown=1000:1000 app ./app
USER user

EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
