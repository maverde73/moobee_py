from __future__ import annotations
from typing import Optional
from db.settings import get_settings, get_engine
from db.models import SQLModel, apply_schema

class DBContext:
    def __init__(self, *, ensure_schema: bool = True, ensure_tables: bool = False, dispose_on_exit: bool = False):
        self.ensure_schema = ensure_schema
        self.ensure_tables = ensure_tables
        self.dispose_on_exit = dispose_on_exit
        self._settings = None
        self._engine = None

    def __enter__(self):
        self._settings = get_settings()
        self._engine = get_engine()
        if self.ensure_schema:
            with self._engine.begin() as conn:
                conn.exec_driver_sql(f'CREATE SCHEMA IF NOT EXISTS "{self._settings.PG_SCHEMA}";')
        apply_schema(self._settings.PG_SCHEMA)
        if self.ensure_tables:
            SQLModel.metadata.create_all(self._engine)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.dispose_on_exit and self._engine is not None:
            self._engine.dispose()

    @property
    def engine(self):
        return self._engine

    @property
    def schema(self):
        return self._settings.PG_SCHEMA