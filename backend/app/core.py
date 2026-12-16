import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATA = Path(os.getenv("DEVGUARD_DATA", ROOT / ".data")).resolve()
DATA.mkdir(exist_ok=True, parents=True)
PROVIDERS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
}
PROVIDER = os.getenv("DEVGUARD_PROVIDER", "openai")
MODEL = os.getenv("DEVGUARD_MODEL")
KEY = os.getenv("DEVGUARD_API_KEY")
AI = bool(KEY and MODEL and PROVIDER in PROVIDERS)
TOOLS = {"Bandit": "Security", "Ruff": "Code Quality", "pip-audit": "Dependencies"}
