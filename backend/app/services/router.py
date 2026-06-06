from langchain_core.messages import SystemMessage, HumanMessage
from langchain_groq import ChatGroq
from app.models.schemas import RouterDecision
from app.utils.logger import get_logger
import os
from dotenv import load_dotenv

load_dotenv()
logger = get_logger("router")

model = os.getenv("MODEL")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
llm = ChatGroq(model=model, temperature=0.2)

ROUTER_SYSTEM = """You are a descision maker to decide whether a web search is needed or not for a technical blog content. 
        If the topic's content needs current information from internt then do webserach else not.
        If the web serach is needed, generate the list of queries to search."""

def run_router(state):
    decision_llm = llm.with_structured_output(RouterDecision)
    decision = decision_llm.invoke([
        SystemMessage(content=ROUTER_SYSTEM),
        HumanMessage(content=f"Topic: {state['topic']}")
    ])
    logger.info(f"router decides for needs_research = {decision.needs_research}")

    return {
        "needs_research": decision.needs_research,
        "queries": decision.queries
    }