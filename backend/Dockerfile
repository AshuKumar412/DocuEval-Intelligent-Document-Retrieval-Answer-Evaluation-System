FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/var/lib/docueval/models \
    SENTENCE_TRANSFORMERS_HOME=/var/lib/docueval/models

WORKDIR /app

# Create non-root user and persistent directories
RUN groupadd --gid 1000 docueval \
    && useradd --uid 1000 --gid docueval --shell /bin/bash --create-home docueval \
    && mkdir -p /var/lib/docueval/data/uploads \
                /var/lib/docueval/data/processed \
                /var/lib/docueval/data/chroma_db \
                /var/lib/docueval/data/reports \
                /var/lib/docueval/data/evaluation \
                /var/lib/docueval/models \
    && chown -R docueval:docueval /var/lib/docueval /app

COPY requirements-prod.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements-prod.txt

COPY --chown=docueval:docueval app ./app
COPY --chown=docueval:docueval main.py .

USER docueval

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/live', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers"]
