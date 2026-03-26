from app.models.schemas import RouterDecision
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from app.tools.tavily_search import search
from app.services.planner import run_planner
from app.services.creator import run_creator
from app.services.merger import run_merger
from app.utils.logger import get_logger

logger = get_logger(__name__)
llm = ChatOllama(model="mistral", temperature=0.3)

ROUTER_SYSTEM = """You are a routing module for a technical blog planner.Decide whether web research is needed BEFORE planning. If the topic needs current information from internt then do webserach else not"""

def router_node(state):
    decision_llm = llm.with_structured_output(RouterDecision)

    decision = decision_llm.invoke([
        SystemMessage(content=ROUTER_SYSTEM),
        HumanMessage(content=f"Topic: {state['topic']}")
    ])

    return {
        "needs_research": decision.needs_research,
        "queries": decision.queries
    }


def research_node(state):
    evidence = []

    for q in state.get("queries", []):
        results = search(q)
        evidence.extend(results)

    return {"evidence": evidence}


def planner_node(state):
    """Generate blog plan from topic and evidence."""
    return run_planner(state)


def creator_node(state):
    """Create a section for the given task."""
    return run_creator(state)


def merger_node(state):
    """Merge sections into final blog post."""
    return run_merger(state)