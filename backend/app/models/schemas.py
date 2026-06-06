from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Literal, Union

class Task(BaseModel):
    id: int
    title: str
    brief: str

class Plan(BaseModel):
    blog_title: str
    tasks: List[Task]

class EvidenceItem(BaseModel):
    title: str
    url: str
    published_at: Optional[str] = None
    snippet: Optional[str] = None
    source: Optional[str] = None

class RouterDecision(BaseModel):
    needs_research: Union[bool, str]
    queries: List[str] = Field(default_factory=list)

    @field_validator("needs_research", mode="before")
    @classmethod
    def coerce_bool(cls, v):
        if isinstance(v, str):
            return v.strip().lower() == "true"
        return v

class EvidencePack(BaseModel):
    evidence: List[EvidenceItem] = Field(default_factory=list)