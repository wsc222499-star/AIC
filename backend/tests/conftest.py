import os

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["AI_PROVIDER"] = "demo"
os.environ["AI_API_KEY"] = ""
os.environ["AI_MODEL"] = ""
os.environ["SAVE_HISTORY"] = "true"
os.environ["RATE_LIMIT_PER_MINUTE"] = "200"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.main import app
from app.services.conversion_service import cache


@pytest.fixture(autouse=True)
def reset_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    cache.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client

