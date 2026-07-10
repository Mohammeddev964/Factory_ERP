import os
import sys
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse

# Make sure imports work when running directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app

# Path to the built frontend
dist_path = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if dist_path.exists():
    # Serve static files (JS, CSS, images)
    app.mount("/assets", StaticFiles(directory=str(dist_path / "assets")), name="assets")

    # Serve index.html for all non-API routes (SPA fallback)
    index_file = dist_path / "index.html"

    @app.middleware("http")
    async def spa_fallback(request, call_next):
        path = request.url.path
        # Skip API routes
        if path.startswith("/api/") or path.startswith("/docs") or path.startswith("/redoc") or path.startswith("/openapi"):
            return await call_next(request)
        # Skip static assets
        if path.startswith("/assets/"):
            return await call_next(request)
        # Serve index.html for all other routes (SPA)
        return FileResponse(str(index_file))

    print(f"✅ Serving frontend from: {dist_path}")
else:
    print(f"⚠️  Frontend dist not found at: {dist_path}")
    print("   Run 'npx vite build' in the frontend directory first.")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run("run_deploy:app", host="0.0.0.0", port=port)
