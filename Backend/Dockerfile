FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (secrets and caches are excluded by Backend/.dockerignore)
COPY . .

# Create necessary directories
RUN mkdir -p models uploads temp

# Expose port
EXPOSE 8000

# Apply database migrations, then run the application.
# An existing database created before Alembic needs `alembic stamp head` once.
CMD ["sh", "-c", "alembic upgrade head && python run_server.py"]
