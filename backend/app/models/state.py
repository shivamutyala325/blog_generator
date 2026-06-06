from typing import TypedDict, List, Annotated
import operator
from .schemas import Plan, EvidenceItem

class State(TypedDict):
    topic: str
    needs_research: bool
    queries: List[str]
    evidence: List[EvidenceItem]
    plan: Plan
    sections: Annotated[List[str], operator.add]
    final: str