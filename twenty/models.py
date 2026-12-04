from typing import Literal

from pydantic import BaseModel, Field


class Reply(BaseModel):
    answer: Literal["yes", "no", "sometimes", "unsure"]
    closeness: int = Field(default=50, ge=0, le=100)


class Hint(BaseModel):
    hint: str = Field(max_length=200)
