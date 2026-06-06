from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.models.schemas import Plan
from app.utils.logger import get_logger

import os
from dotenv import load_dotenv

load_dotenv()
logger = get_logger("planner")

model = os.getenv("MODEL")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
reasoning_llm = ChatGroq(model=model, temperature=0.8)

def run_planner(state):
    logger.info("Running planner")

    structured_llm = reasoning_llm.with_structured_output(Plan)

    plan = structured_llm.invoke([
        SystemMessage(content="You are a planning agent, make a plan for generating a blog post with 3 to 5 sections"),
        HumanMessage(content=f"""
        Topic: {state['topic']}
        Evidence: {state.get('evidence', [])}
        """)
    ])

    return {"plan": plan}