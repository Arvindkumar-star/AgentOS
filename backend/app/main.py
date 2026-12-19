"""AgentOS FastAPI application entrypoint."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.app_name} API",
        description="Autonomous Multi-Agent Enterprise Workforce Platform",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        # Returning JSONResponse keeps CORS headers intact so the browser shows the real message.
        detail = str(exc) if settings.debug else "Internal server error."
        return JSONResponse(status_code=500, content={"detail": detail})

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
