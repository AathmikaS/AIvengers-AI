"""Student persistence model."""

from datetime import date

from sqlalchemy import Date, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base


class Student(Base):
    """A student's core profile and education-related information."""

    __tablename__ = "students"

    student_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True, index=True)
    access_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    education_level: Mapped[str] = mapped_column(String(100), nullable=False)
    skills: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    experience: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    academic_results: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    interests: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
