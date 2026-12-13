"""Tests for SQLAlchemy database connectivity."""

from sqlalchemy import create_engine

from backend.database import check_database_connection


def test_database_connection_executes_simple_query() -> None:
    test_engine = create_engine("sqlite:///:memory:")
    try:
        assert check_database_connection(test_engine) is True
    finally:
        test_engine.dispose()
