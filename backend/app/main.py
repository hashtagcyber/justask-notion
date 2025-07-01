from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.api.routes import router as api_router
from app.core.database import init_db
from app.core.auth import get_current_user
import os
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.on_event("startup")
def on_startup():
    init_db()

# CORS configuration
def get_cors_origins():
    # Check for specific frontend URL
    frontend_url = os.environ.get("FRONTEND_URL")
    if frontend_url:
        return [frontend_url]
    
    # Check for comma-separated list of allowed origins
    allowed_origins = os.environ.get("ALLOWED_ORIGINS")
    if allowed_origins:
        return [origin.strip() for origin in allowed_origins.split(",")]
    
    # Default to open CORS for development
    return ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(api_router, prefix="/api")

# Health endpoints (must come before frontend mounting)
@app.get("/health")
def health():
    return {"status": "ok"}

# Define frontend path
frontend_dist_path = Path(__file__).parent.parent.parent / "frontend" / "dist"

# Root route for SPA
@app.get("/")
async def serve_root():
    """Serve the frontend for the root path"""
    index_path = frontend_dist_path / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    else:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Frontend not found")

# Mount static files for assets (CSS, JS, images)
if frontend_dist_path.exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist_path / "assets")), name="assets")
    app.mount("/vite.svg", StaticFiles(directory=str(frontend_dist_path)), name="favicon")

# Catch-all route for SPA - must come after static file mounting
@app.get("/{full_path:path}")
async def serve_spa(request: Request, full_path: str):
    """Serve the frontend for all routes that don't match API endpoints or static assets"""
    
    # Log suspicious paths
    if ".." in full_path or full_path.startswith("/") or "\\" in full_path:
        logger.warning(f"Suspicious path attempt from {request.client.host}: {full_path}")
    
    # Skip API routes
    if full_path.startswith("api/"):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="API endpoint not found")
    
    # Skip health endpoint
    if full_path == "health":
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Health endpoint not found")
    
    # Skip static assets
    if full_path.startswith("assets/") or full_path == "vite.svg":
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Static asset not found")
    
    # Serve index.html for all other routes (SPA routing)
    index_path = frontend_dist_path / "index.html"
    
    if index_path.exists():
        return FileResponse(str(index_path))
    else:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Frontend not found")
