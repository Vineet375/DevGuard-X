import os
import tempfile

import pytest

scratch = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DEVGUARD_DATA"] = scratch.name
os.environ["DEVGUARD_API_KEY"] = ""
# Never let a developer's .env or cloud connection reach drop_all.
os.environ["DATABASE_URL"] = ""
os.environ["DEVGUARD_MODE"] = "local"
os.environ["CORS_ORIGINS"] = ""
os.environ["RENDER"] = ""
os.environ["RENDER_EXTERNAL_HOSTNAME"] = ""


@pytest.fixture
def client():
    from app.main import app
    from app.models import Base, engine
    from fastapi.testclient import TestClient

    Base.metadata.drop_all(engine)
    with TestClient(app) as test:
        yield test
    engine.dispose()
