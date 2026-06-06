from app.services.planner import run_planner
from app.services.creator import run_creator
from app.services.merger import run_merger
from app.services.router import run_router
from app.services.searcher import run_search
from app.utils.logger import get_logger

logger = get_logger(__name__)

def router_node(state):
    """Route the descision wether a websearch is needed or not. If needed then gives the list of queries to search for"""
    return run_router(state)

def research_node(state):
   """Does the websearch on a query and return the list of top results"""
   return run_search(state)

def planner_node(state):
    """Generate blog plan for the given topic by referring the given evidences."""
    return run_planner(state)

def creator_node(state):
    """Create a section for the given task."""
    return run_creator(state)

def merger_node(state):
    """Merge sections into final blog post."""
    return run_merger(state)