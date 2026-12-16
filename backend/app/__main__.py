import os

import uvicorn

from . import core


def main():
    container = os.getenv("DEVGUARD_CONTAINER") == "1"
    port = int(os.getenv("PORT", "10000") if core.DEMO else "8000")
    if not 1 <= port <= 65535:
        raise RuntimeError("Invalid PORT")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0" if core.DEMO or container else "127.0.0.1",
        port=port,
        workers=1,
        limit_concurrency=40,
        timeout_keep_alive=5,
        access_log=not core.DEMO,
    )


if __name__ == "__main__":
    main()
