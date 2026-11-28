"""MediFlow AI — FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import routes_auth, routes_catalog, routes_chat, routes_staff
from app.core.config import settings
from app.database.seed import seed_all
from app.database.session import SessionLocal, engine
from app.models import Base
from app.services.errors import MediFlowError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("mediflow")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    if settings.seed_on_startup:
        with SessionLocal() as db:
            inserted = seed_all(db)
            if inserted:
                logger.info("Synthetic demo data seeded.")
    logger.info(
        "MediFlow AI ready · env=%s · ai=%s · demo=%s",
        settings.environment,
        settings.ai_provider,
        settings.demo_mode,
    )
    yield


app = FastAPI(
    title="MediFlow AI",
    description=(
        "Autonomous multilingual hospital receptionist. Administrative automation only; "
        "this prototype does not provide medical advice and is not clinically validated."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(MediFlowError)
async def mediflow_error_handler(request: Request, exc: MediFlowError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message, **exc.details}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(part) for part in first.get("loc", [])[1:]) or "request"
    message = first.get("msg", "Invalid request.")
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation_error", "message": f"{field}: {message}"}},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_error",
                "message": "Something went wrong. Please try again or contact hospital staff.",
            }
        },
    )


api_prefix = settings.api_prefix
app.include_router(routes_catalog.router, prefix=api_prefix)
app.include_router(routes_chat.router, prefix=api_prefix)
app.include_router(routes_auth.router, prefix=api_prefix)
app.include_router(routes_staff.router, prefix=api_prefix)


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "MediFlow AI",
        "status": "running",
        "docs": "/docs",
        "api": api_prefix,
        "demo_mode": settings.demo_mode,
    }
