from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  (tabloları Base.metadata'ya kaydeder)
from app.core.config import get_settings
from app.core.db import Base

url = context.config.attributes.get("database_url") or get_settings().database_url
engine = create_engine(url, poolclass=pool.NullPool)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
