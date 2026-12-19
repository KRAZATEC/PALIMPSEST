import os
from pathlib import Path

from alembic import context
from sqlalchemy import URL, create_engine

home = Path(context.config.attributes.get("home", os.getenv("PAL_HOME", ".local")))
home.mkdir(parents=True, exist_ok=True)
engine = create_engine(URL.create("sqlite", database=str(home / "memory.db")))
with engine.begin() as conn:
    conn.exec_driver_sql("PRAGMA journal_mode=WAL")
    context.configure(connection=conn)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
