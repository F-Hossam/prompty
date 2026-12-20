from typing import Literal
from pydantic import BaseModel
from pydantic.dataclasses import dataclass


class Output(BaseModel):
    category: Literal["billing", "technical", "account", "general"]
    summary: str


@dataclass
class PromptConfig:
    id: int
    input: str
    output: Output
