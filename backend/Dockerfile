FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

EXPOSE 8000

# Apply database migrations, add missing reference data and demo accounts (development only),
# then start the API process.
CMD ["sh", "-c", "python -m alembic upgrade head && python -m app.seed --startup && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
