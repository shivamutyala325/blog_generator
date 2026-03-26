from tavily import TavilyClient
from app.core.config import TAVILY_API_KEY
from app.utils.logger import get_logger

logger = get_logger(__name__)

client = TavilyClient(api_key=TAVILY_API_KEY)

def search(query: str):
    logger.info(f"Searching: {query}")
    
    try:
        response = client.search(query=query, search_depth="advanced", max_results=5)
        return response["results"]
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return []