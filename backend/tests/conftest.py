import os
import tempfile

import pytest

scratch = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DEVGUARD_DATA"] = scratch.name
os.environ["DEVGUARD_API_KEY"] = ""


@pytest.fixture
def client():
    from app.main import app
    from app.models import Base, engine
    from fastapi.testclient import TestClient

    Base.metadata.drop_all(engine)
    with TestClient(app) as test:
        yield test
    engine.dispose()
