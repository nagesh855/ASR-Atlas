from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db

router = APIRouter()


@router.get("")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/database")
def database_health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@router.get("/postgis")
def postgis_health(db: Session = Depends(get_db)) -> dict[str, str]:
    version = str(db.execute(text("SELECT PostGIS_Full_Version()")).scalar_one())
    return {"status": "ok", "postgis": version}
