FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y fonts-dejavu-core && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
RUN pip install uv

# Copy dependency files first (Docker caches this layer)
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv pip install --system -r pyproject.toml

# Copy the rest of the project
COPY src/ src/
COPY main.py .
COPY data/ data/

# Default command
CMD ["python", "main.py"]