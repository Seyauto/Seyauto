"""Test bootstrap: forces mock LLM mode and an isolated sqlite/storage sandbox
*before* any app module is imported, since settings/engine are bound at
import time."""
import os
import shutil
from pathlib import Path

import pytest

_TEST_DATA_DIR = Path(__file__).resolve().parent / "_tmp_test_data"
if _TEST_DATA_DIR.exists():
    shutil.rmtree(_TEST_DATA_DIR)
_TEST_DATA_DIR.mkdir(parents=True, exist_ok=True)

os.environ["MOCK_LLM"] = "true"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DATA_DIR / 'test.db'}"
os.environ["STORAGE_DIR"] = str(_TEST_DATA_DIR / "storage")
os.environ["CHROMA_DIR"] = str(_TEST_DATA_DIR / "storage" / "chroma")

from fastapi.testclient import TestClient  # noqa: E402

import app.services.vector_store as vector_store_module  # noqa: E402
from app.core.database import Base, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_state():
    init_db()
    yield
    Base.metadata.drop_all(bind=engine)
    vector_store_module._store = None


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
