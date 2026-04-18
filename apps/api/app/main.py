"""FastAPI entrypoint.

Wires:
  - route modules (uploads, generate, jobs)
  - static media at /media/uploads and /media/outputs
  - DB bootstrap (create tables if missing)
  - CORS (so the Next.js web app can call the API cross-origin in dev)
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .routes import generate as generate_routes
from .routes import jobs as jobs_routes
from .routes import uploads as uploads_routes

app = FastAPI(title="Screenshot Fail API", version="0.1.0")

# Permissive CORS for MVP; tighten before production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the uploaded source images and generated videos as static files.
# These paths are referenced by the URLs returned in responses.
app.mount(
    "/media/uploads",
    StaticFiles(directory=str(settings.uploads_dir)),
    name="uploads",
)
app.mount(
    "/media/outputs",
    StaticFiles(directory=str(settings.outputs_dir)),
    name="outputs",
)

# Routes
app.include_router(uploads_routes.router)
app.include_router(generate_routes.router)
app.include_router(jobs_routes.router)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}
