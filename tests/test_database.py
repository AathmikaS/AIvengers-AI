"""Tests for SQLAlchemy database connectivity."""

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from backend.database import check_database_connection


def test_database_connection_executes_simple_query() -> None:
    test_engine = create_engine("sqlite:///:memory:")
    try:
        assert check_database_connection(test_engine) is True
    finally:
        test_engine.dispose()


def test_database_connection_reports_operational_failure() -> None:
    class UnavailableEngine:
        def connect(self):
            raise OperationalError("SELECT 1", {}, RuntimeError("database unavailable"))

    assert check_database_connection(UnavailableEngine()) is False
