from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from app.utils.logger import get_logger

logger = get_logger(__name__)
llm = ChatOllama(model="mistral", temperature=0.7)

def run_creator(state):
    """Create a section for a specific task."""
    logger.info(f"Creating section for task: {state.get('task')}")

    task = state.get("task")
    if not task:
        return {"sections": []}

    section_content = llm.invoke([
        SystemMessage(content="Write a detailed blog section based on this evidence for the given task. Be informative and well-structured."),
        HumanMessage(content=f"""
        Task Title: {task.title}
        Task Description: {task.brief}
        Topic: {state.get('topic', 'General Topic')}
        Evidence: {state.get('evidence', [])}
        
        Write the section content:
        """)
    ])

    section_text = f"## {task.title}\n\n{section_content.content}"
    
    return {"sections": [section_text]}