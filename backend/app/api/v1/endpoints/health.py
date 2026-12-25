from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from backend.app.core.config import settings
from backend.app.db.session import engine

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
        "environment": settings.app_env
    }


@router.get("/health/database")
def database_health_check():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT current_database(), current_user")).one()

        return {
            "status": "healthy",
            "database": result[0],
            "user": result[1]
        }

    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database connection unavailable")
