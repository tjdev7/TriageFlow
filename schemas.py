from typing import Literal
from pydantic import BaseModel, Field

Category = Literal["network", "hardware", "software", "access", "other"]
Priority = Literal["low", "medium", "high", "critical"]

class TriageResult(BaseModel):
    category: Category
    priority: Priority
    confidence: float = Field(ge=0.0, le=1.0, description="0-1 confidence in the classification")
    reasoning: str = Field(description="One or two sentences explaining the classification")