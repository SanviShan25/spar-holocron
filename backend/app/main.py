"""SPAR API.

    cd backend && uvicorn app.main:app --reload --port 8000

Routers: twin + forensics (B), growth (C). Person A: add yours below.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.forensics.router import router as forensics_router
from app.growth import router as growth_router
from app.twin.router import router as twin_router

app = FastAPI(title="SPAR")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(twin_router)
app.include_router(forensics_router)
app.include_router(growth_router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}