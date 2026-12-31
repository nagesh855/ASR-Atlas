import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.db.base import Base
from app.db import models  # noqa: F401
from app.db.init_db import enable_postgis


@pytest.fixture
def engine():
    url = os.getenv("TEST_DATABASE_URL", get_settings().test_database_url)
    engine = create_engine(url)
    enable_postgis(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def metadata():
    return Base.metadata
