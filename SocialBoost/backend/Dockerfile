
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install Python dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app ./app

# Copy Alembic migration configuration
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations

# Create non-root application user
RUN useradd --create-home appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Start SocialBoost through the startup module
CMD ["python", "-m", "app.startup"]
