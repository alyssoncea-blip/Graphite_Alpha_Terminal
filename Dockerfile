# Graphite Alpha Terminal — Docker Image
# Institutional-grade financial analytics platform
# ============================================================

FROM python:3.11-slim-bookworm

LABEL maintainer="Graphite Alpha Terminal"
LABEL description="Institutional-grade financial analytics platform"

# Prevent Python from writing pyc files and buffering stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# Set working directory
WORKDIR /app

# Install system dependencies (curl for healthchecks, gcc for compiled deps if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create directories for data layers
RUN mkdir -p bronze silver gold reports

# Expose Dash port
EXPOSE 8050

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8050/ || exit 1

# Default: run the full pipeline + dashboard
CMD ["python", "app.py"]
