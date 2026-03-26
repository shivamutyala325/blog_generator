from pydantic import BaseModel, Field
from typing import List, Optional, Literal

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
    needs_research: bool
    queries: List[str] = Field(default_factory=list)

class EvidencePack(BaseModel):
    evidence: List[EvidenceItem] = Field(default_factory=list)