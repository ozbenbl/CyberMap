import logging

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api import sources, vulnerabilities
from app.core.config import get_settings
from app.core.db import get_session

log = logging.getLogger("cybermap.api")

app = FastAPI(title="CYBERMAP TR API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().cors_origins.split(",") if o.strip()],
    allow_methods=["GET"],
)
app.include_router(sources.router)
app.include_router(vulnerabilities.router)


@app.exception_handler(SQLAlchemyError)
def database_error(request: Request, error: SQLAlchemyError):
    log.error("Veritabanı hatası: %s", type(error).__name__, exc_info=error)
    return JSONResponse({"detail": "Veritabanına şu anda erişilemiyor"}, status_code=503)


@app.get("/health")
def health(session: Session = Depends(get_session)):
    session.execute(text("SELECT 1"))
    return {"status": "ok"}
