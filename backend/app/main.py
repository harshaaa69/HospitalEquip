from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.db.session import engine
from backend.app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    engine.dispose()


app = FastAPI(title=settings.app_name, description="Hospital Equipment Maintenance and Service Tracking System", version="0.1.0", debug=settings.debug, lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "application": settings.app_name,
        "message": "Hospital Equipment Maintenance and Service Tracking API",
        "version": "0.1.0",
        "status": "running"
    }
