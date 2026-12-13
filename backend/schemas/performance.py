"""Student academic performance prediction request and response schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AcademicPerformanceInput(BaseModel):
    """Features available at the end of the second course period."""

    model_config = ConfigDict(extra="forbid")
    studytime: int = Field(ge=1, le=4, description="Weekly study-time band from the UCI codebook")
    failures: int = Field(ge=0, le=3, description="Number of prior class failures recorded in the source")
    schoolsup: Literal["yes", "no"]
    famsup: Literal["yes", "no"]
    paid: Literal["yes", "no"]
    activities: Literal["yes", "no"]
    higher: Literal["yes", "no"]
    internet: Literal["yes", "no"]
    G1: int = Field(ge=0, le=20, description="First-period grade")
    G2: int = Field(ge=0, le=20, description="Second-period grade")

    @field_validator("schoolsup", "famsup", "paid", "activities", "higher", "internet", mode="before")
    @classmethod
    def normalize_yes_no(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class AcademicPerformancePrediction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    predicted_outcome: Literal["below_threshold", "at_or_above_threshold"]
    below_threshold_probability: float = Field(ge=0, le=1)
    probability_is_calibrated: bool = False
    target_definition: str = "Final mathematics grade G3 below 10 out of 20"
    model_name: str
    evaluation_summary: str
    limitation_notice: str = (
        "This experimental estimate is for supportive discussion only. It must not be used to exclude, "
        "discipline, rank, or make other high-stakes decisions about a student."
    )
