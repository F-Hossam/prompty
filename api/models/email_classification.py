from pydantic import BaseModel, StringConstraints
from typing import Annotated
from typing import Literal

class EmailInput(BaseModel):
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]

class EmailOutput(BaseModel):
    category: Literal["billing", "technical", "account", "general"]
    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
