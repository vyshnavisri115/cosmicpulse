# CosmicPulse API Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    libpq-dev \
    curl \
    patch \
    libbz2-dev \
    libcfitsio-dev \
    pkg-config \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy API source code
COPY . .

# Fix import paths for Docker environment
RUN find . -name "*.py" -exec sed -i 's/from api\./from /g' {} \;

# Create non-root user
RUN useradd --create-home --shell /bin/bash cosmic && \
    chown -R cosmic:cosmic /app
USER cosmic

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
