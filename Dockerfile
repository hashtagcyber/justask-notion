# Stage 1: Build frontend (Vite React)
FROM node:18-alpine AS frontend-build
WORKDIR /app/frontend

# Copy package files and install dependencies
COPY frontend/package*.json ./
RUN npm ci

# Copy frontend source
COPY frontend/ ./

# Set environment variables for frontend build
ARG DESCOPE_PROJECT_ID
ARG API_BASE_URL=http://localhost:8000
ENV VITE_DESCOPE_PROJECT_ID=${DESCOPE_PROJECT_ID}
ENV VITE_API_BASE_URL=${API_BASE_URL}

# Build frontend
RUN npm run build

# Stage 2: Build backend (FastAPI)
FROM python:3.11-slim AS backend-build
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./

# Final stage: Combine and serve
FROM python:3.11-slim AS final
WORKDIR /app

# Install curl for health checks
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy built frontend
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

# Copy backend and install dependencies
COPY --from=backend-build /app/backend ./backend
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Copy startup script
COPY start.sh ./
RUN chmod +x start.sh

# Change ownership to non-root user
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["./start.sh"] 