FROM python:3.12-slim

WORKDIR /app

# Install Node.js for building frontend
RUN apt-get update && apt-get install -y curl && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    rm -rf /var/lib/apt/lists/*

# Copy all files
COPY . .

# Build frontend
WORKDIR /app/frontend
RUN npm install && npx vite build

# Backend setup
WORKDIR /app/backend
RUN pip install --no-cache-dir -r requirements.txt

# Production defaults
ENV ENVIRONMENT=production

# Run
EXPOSE 10000
CMD uvicorn run_deploy:app --host 0.0.0.0 --port ${PORT:-10000}
