"""Small forward-only schema upgrades for the current local SQLite app."""

from sqlalchemy import Engine, inspect, text


def migrate_student_profile_fields(engine: Engine) -> None:
    """Add profile JSON fields and owner-token hash to older SQLite student tables."""
    inspector = inspect(engine)
    if "students" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("students")}
    missing = {"skills", "experience", "access_token_hash"} - existing
    if not missing:
        return
    if engine.dialect.name != "sqlite":
        raise RuntimeError(
            "Student profile fields need a database migration for this SQL dialect; "
            "automatic migration currently supports SQLite."
        )
    with engine.begin() as connection:
        # Recheck inside the transaction in case another process already upgraded it.
        current = {column["name"] for column in inspect(connection).get_columns("students")}
        for field in sorted(missing - current):
            if field == "access_token_hash":
                connection.execute(text("ALTER TABLE students ADD COLUMN access_token_hash VARCHAR(64)"))
            else:
                connection.execute(text(f"ALTER TABLE students ADD COLUMN {field} JSON NOT NULL DEFAULT '[]'"))
