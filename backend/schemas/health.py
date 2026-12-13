"""Response schema for the health endpoint."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Simple indication that the API process is responding."""

    status: Literal["ok"]
    message: str
