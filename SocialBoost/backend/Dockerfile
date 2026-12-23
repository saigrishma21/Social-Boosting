
# ==========================================
# SOCIALBOOST BACKEND - DOCKER CONFIGURATION
# ==========================================

FROM python:3.12-slim

# Application directory
WORKDIR /app

# Python runtime settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install Python dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy FastAPI application
COPY app ./app

# Create non-root application user
RUN useradd --create-home appuser \
    && chown -R appuser:appuser /app

USER appuser

# FastAPI port
EXPOSE 8000

# Start SocialBoost API
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
