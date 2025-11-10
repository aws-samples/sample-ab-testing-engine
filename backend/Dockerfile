FROM python:3.11-slim

WORKDIR /app

# Install system dependencies including curl for health checks
# Note: Version pinning format for Debian - use specific version available in the base image
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl=8.* \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create non-root user for security
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

EXPOSE 8000

# Add health check - checks /health endpoint every 30s with 5s timeout
# Starts health checks after 30s to allow app startup, marks unhealthy after 3 consecutive failures
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "300", "--timeout-graceful-shutdown", "30"]
