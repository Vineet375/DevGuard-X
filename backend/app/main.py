from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .api import router
from .models import Base, Scan, Session, engine
from .services import jobs


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session.begin() as db:
        for scan in db.scalars(select(Scan).where(Scan.status.in_(jobs.ACTIVE))):
            jobs.fail(scan, "Interrupted by application restart.")
    yield


app = FastAPI(title="DevGuard X", lifespan=lifespan)
origins = [
    f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 8000)
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["POST", "GET", "DELETE"],
    allow_headers=["Content-Type"],
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def local(request: Request, call_next):
    if request.headers.get("origin") not in [None, *origins]:
        return JSONResponse({"detail": "Untrusted origin."}, 403)
    try:
        return await call_next(request)
    except Exception:
        return JSONResponse(
            {"detail": "Internal error. Check local database and tool availability."},
            500,
        )


app.include_router(router)
