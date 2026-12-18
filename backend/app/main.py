import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import core, demo
from .api import router
from .database import initialize
from .models import Base, Scan, Session
from .services import jobs


@asynccontextmanager
async def lifespan(app):
    try:
        initialize(Base.metadata)
        with Session.begin() as db:
            for scan in db.scalars(select(Scan).where(Scan.status.in_(jobs.ACTIVE))):
                jobs.fail(scan, "Interrupted by application restart.")
                scan.status = "Interrupted"
    except Exception:
        raise RuntimeError(
            "Storage initialization failed. Check the database settings, schema and access."
        ) from None
    yield


app = FastAPI(title="DevGuard X", lifespan=lifespan)


def error(code, detail):
    return JSONResponse({"detail": detail}, code, headers={"Cache-Control": "no-store"})


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.headers.get("origin") not in [None, *core.ORIGINS]:
        return error(403, "Untrusted origin.")
    if core.DEMO:
        budget = demo.health_checks if request.url.path == "/api/health" else demo.requests
        if not budget.allow():
            return error(429, "Public demo is busy. Retry in a minute.")
        if request.method not in {"POST", "GET", "HEAD"}:
            return error(403, "This operation is disabled in the public demo.")
        length = request.headers.get("content-length", "0")
        if (
            "transfer-encoding" in request.headers
            or not length.isdecimal()
            or len(length) > 4
            or int(length) > 2048
        ):
            return error(413, "Demo requests must be at most 2 KiB.")
    try:
        async with asyncio.timeout(15 if core.DEMO else None):
            response = await call_next(request)
        if core.DEMO:
            response.headers["Cache-Control"] = "private, no-store"
        return response
    except TimeoutError:
        return error(504, "Request timed out.")
    except Exception:
        return error(500, "Internal error. Check database and tool availability.")


app.add_middleware(
    CORSMiddleware,
    allow_origins=core.ORIGINS,
    allow_methods=["POST", "GET"] if core.DEMO else ["POST", "GET", "DELETE"],
    allow_headers=["Content-Type", "X-DevGuard-Session", "Authorization"],
    allow_credentials=False,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=core.HOSTS)
app.include_router(router)
