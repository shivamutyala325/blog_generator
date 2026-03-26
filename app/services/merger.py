import pathlib
from app.utils.logger import get_logger

logger = get_logger(__name__)

def run_merger(state):
    logger.info("Merging sections")

    title = state["plan"].blog_title
    body = "\n\n".join(state["sections"])

    final = f"# {title}\n\n{body}"


    return {"final": final}