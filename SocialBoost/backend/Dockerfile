
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install Python dependencies
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY app ./app

# Copy Alembic migration configuration and files
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations

# Create non-root application user
RUN useradd --create-home appuser && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Start FastAPI application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
