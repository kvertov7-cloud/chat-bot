import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.config import get_settings
from app.routers import auth, chat

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("supportbot")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("SupportBot API started")
    yield
    logger.info("SupportBot API stopped")


settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0", description="API чат-бота технической поддержки", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.perf_counter()
    try:
        response = await call_next(request)
        duration = (time.perf_counter() - started) * 1000
        logger.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, response.status_code, duration)
        return response
    except Exception:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        raise


app.include_router(auth.router)
app.include_router(chat.router)


@app.get("/", include_in_schema=False)
async def frontend() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/health", tags=["Система"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
