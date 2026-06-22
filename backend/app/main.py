"""SmartyWallet FastAPI application entrypoint."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api import admin_router, auth_router, catalog_router, wallet_router
from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import configure_logging, get_logger

configure_logging()
log = get_logger("smartywallet")

app = FastAPI(
    title="SmartyWallet API",
    version=__version__,
    description="Multi-store closed-loop prepaid wallet.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    log.warning("AppError %s: %s", exc.code, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message},
    )


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name, "version": __version__}


app.include_router(auth_router.router)
app.include_router(wallet_router.router)
app.include_router(catalog_router.router)
app.include_router(admin_router.router)
