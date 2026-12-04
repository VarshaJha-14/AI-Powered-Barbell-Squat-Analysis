"""FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.api.routes_jobs import router as jobs_router
from app.api.routes_meta import router as meta_router
from app.jobs.errors import PipelineError
from app.jobs.runner import shutdown_executor
from app.jobs.store import cleanup_expired_jobs, ensure_data_dirs


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_data_dirs()
    cleanup_expired_jobs()
    yield
    shutdown_executor()


app = FastAPI(
    title="Novulis Squat Analyzer API",
    version=config.APP_VERSION,
    description="Computer vision + document-grounded AI barbell squat analysis",
    lifespan=lifespan,
)

# Allow local Vite dev server during development

# Allow local development and deployed frontend
import os

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://novulis-site.onrender.com",
]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.exception_handler(PipelineError)
async def pipeline_error_handler(_: Request, exc: PipelineError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())


app.include_router(meta_router)
app.include_router(jobs_router)

# Serve built frontend SPA when available (single deployable container per Doc 06 §1.2)
if config.FRONTEND_DIST_DIR.exists():
    assets_dir = config.FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        candidate = config.FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(config.FRONTEND_DIST_DIR / "index.html")
