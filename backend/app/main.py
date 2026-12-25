import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import core, demo
from .api import router
from .database import initialize
from .models import Base, Scan, Session
from .services import jobs, remote_jobs, worker_auth
from .services.remote_protocol import LIMIT


async def monitor():
    while True:
        await asyncio.sleep(15)
        # A transient storage failure gets another sweep. Every request checks its own lease.
        with suppress(Exception):
            await asyncio.to_thread(remote_jobs.sweep)


@asynccontextmanager
async def lifespan(app):
    try:
        initialize(Base.metadata)
        with Session.begin() as db:
            for scan in db.scalars(select(Scan).where(Scan.status.in_(jobs.ACTIVE))):
                if scan.remote:
                    continue
                jobs.fail(scan, "Interrupted by application restart.", "Interrupted")
    except Exception:
        raise RuntimeError(
            "Storage initialization failed. Check the database settings, schema and access."
        ) from None
    remote_jobs.sweep()
    task = asyncio.create_task(monitor()) if remote_jobs.enabled() else None
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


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
        worker = request.url.path.startswith("/api/worker/")
        limit = LIMIT if worker else 2048
        length = request.headers.get("content-length", "0")
        if (
            "transfer-encoding" in request.headers
            or not length.isdecimal()
            or len(length) > len(str(limit))
            or int(length) > limit
        ):
            return error(
                413,
                "Worker request too large."
                if worker
                else "Demo requests must be at most 2 KiB.",
            )
    try:
        async with asyncio.timeout(15 if core.DEMO else None):
            response = await call_next(request)
        if core.DEMO:
            response.headers["Cache-Control"] = "private, no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["X-Frame-Options"] = "DENY"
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


@app.post("/api/worker/{action}", include_in_schema=False)
async def worker(action: str, request: Request):
    if not remote_jobs.enabled() or action not in remote_jobs.ACTIONS:
        raise HTTPException(404, "Unavailable.")
    auth = request.headers.getlist("authorization")
    if (
        len(auth) != 1
        or "origin" in request.headers
        or "x-devguard-session" in request.headers
    ):
        raise HTTPException(401, "Worker authentication required.")
    length = int(request.headers.get("content-length", "0"))
    if (
        not 0 < length <= LIMIT
        or request.headers.get("content-type") != "application/json"
        or request.url.query
    ):
        raise HTTPException(400, "Expected a bounded JSON body.")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > length:
            raise HTTPException(413, "Worker request too large.")
        raw.extend(chunk)
    if len(raw) != length:
        raise HTTPException(400, "Incomplete worker request.")
    run = await run_in_threadpool(worker_auth.verify, auth[0], action, raw)
    return await run_in_threadpool(remote_jobs.handle, run, action, raw)
