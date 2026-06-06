# graph imports
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from app.models.state import State
from app.graph.nodes import (
    planner_node,
    creator_node,
    merger_node,
    router_node,
    research_node
)

def route_next(state):
    return "research" if state.get("needs_research") else "planner"


def spanout(state):
    """Create parallel Send nodes for each task in the plan."""
    return [Send("creator", {"task": task}) for task in state["plan"].tasks]


def build_graph():
    graph = StateGraph(State)

    graph.add_node("router", router_node)
    graph.add_node("research", research_node)
    graph.add_node("planner", planner_node)
    graph.add_node("creator", creator_node)
    graph.add_node("merger", merger_node)

    # START → router
    graph.add_edge(START, "router")

    # router → conditional
    graph.add_conditional_edges(
        "router",
        route_next,
        ["research", "planner"]
    )

    # research → planner
    graph.add_edge("research", "planner")

    # planner → parallel creators
    graph.add_conditional_edges("planner", spanout, ["creator"])

    # creator → merger → END
    graph.add_edge("creator", "merger")
    graph.add_edge("merger", END)

    return graph.compile()