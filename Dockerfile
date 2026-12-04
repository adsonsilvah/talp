FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

RUN useradd -m -u 1000 user

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY --chown=user:user app.py ./
COPY --chown=user:user assets ./assets
COPY --chown=user:user data/processed ./data/processed
COPY --chown=user:user pages ./pages
COPY --chown=user:user src ./src

USER user

EXPOSE 7860

CMD ["sh", "-c", "gunicorn app:server --bind 0.0.0.0:${PORT:-7860} --workers 2 --threads 4 --timeout 120 --access-logfile -"]
