import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text

ROOT = Path(__file__).resolve().parents[1]

# app.main içe aktarılırken ayar gerekir; testler veritabanı oturumunu zaten değiştirir.
os.environ.setdefault("DATABASE_URL", os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://localhost/yok_test"))


@pytest.fixture(scope="session")
def engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL tanımlı değil (bkz. docs/ASAMALAR.md)")
    # Testler tabloları boşaltır: yanlışlıkla gerçek veritabanına bağlanmayı engelle.
    if not make_url(url).database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL veritabanı adı '_test' ile bitmeli")
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean(engine):
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE vulnerabilities, sync_logs RESTART IDENTITY"))
