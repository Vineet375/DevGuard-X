import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
RENDER = os.getenv("RENDER") == "true" or bool(os.getenv("RENDER_EXTERNAL_HOSTNAME"))
MODE = os.getenv("DEVGUARD_MODE", "demo" if RENDER else "local")
if MODE not in {"local", "demo"} or (RENDER and MODE != "demo"):
    raise RuntimeError("Use DEVGUARD_MODE=demo on Render.")
DEMO = MODE == "demo"
_revision = os.getenv("RENDER_GIT_COMMIT", "")
REVISION = _revision if RENDER and re.fullmatch("[0-9a-f]{40}", _revision) else None
DATA = Path(os.getenv("DEVGUARD_DATA", ROOT / ".data")).resolve()
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if RENDER and not DATABASE_URL:
    raise RuntimeError("Render requires DATABASE_URL for persistent demo storage.")


def origins(raw):
    values = []
    for value in raw.split(","):
        value = value.strip().rstrip("/")
        parsed = urlsplit(value)
        local = parsed.hostname in ("localhost", "127.0.0.1")
        if (
            not parsed.hostname
            or not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]+)?", parsed.netloc)
            or parsed.scheme not in ({"https", "http"} if local else {"https"})
            or parsed.port == 0
            or value != f"{parsed.scheme}://{parsed.netloc}"
            or (not DEMO and not local)
        ):
            raise RuntimeError("CORS_ORIGINS must contain explicit trusted origins.")
        values.append(value)
    return values


DEFAULT_ORIGINS = (
    "https://devguard-x.vercel.app"
    if DEMO
    else ",".join(
        f"http://{host}:{port}"
        for host in ("localhost", "127.0.0.1")
        for port in (5173, 8000)
    )
)
ORIGINS = origins(os.getenv("CORS_ORIGINS") or DEFAULT_ORIGINS)
HOSTS = ["localhost", "127.0.0.1", "testserver"]
if host := os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    if not re.fullmatch(r"[A-Za-z0-9.-]+", host):
        raise RuntimeError("Invalid Render hostname.")
    HOSTS.append(host)
    ORIGINS.append(f"https://{host}")

PROVIDERS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
}
PROVIDER = os.getenv("DEVGUARD_PROVIDER", "openai")
MODEL = os.getenv("DEVGUARD_MODEL")
KEY = None if DEMO else os.getenv("DEVGUARD_API_KEY")
AI = bool(KEY and MODEL and PROVIDER in PROVIDERS)
TOOLS = {"Bandit": "Security", "Ruff": "Code Quality", "pip-audit": "Dependencies"}


def policy_tool(scanner):
    return "pip-audit" if scanner == "PyPI" else scanner
