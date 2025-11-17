FROM python:3.11-slim

LABEL maintainer="Support Intelligence Agent"
LABEL description="Customer Support Intelligence Agent with Llama Stack"

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ /app/src/
COPY config/ /app/config/
COPY notebooks/ /app/notebooks/

# Create directories
RUN mkdir -p /app/logs /app/data/exports /app/data/sample_tickets

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Expose Jupyter port
EXPOSE 8888

# Default command (can be overridden)
CMD ["python", "-m", "jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
