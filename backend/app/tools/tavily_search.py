from tavily import TavilyClient
from app.utils.logger import get_logger
import os
from dotenv import load_dotenv

load_dotenv()
logger = get_logger("tavily_search")

TAVILY_API_KEY = os.getenv("TAVILY_APIKEY")
client = TavilyClient(api_key=TAVILY_API_KEY)

def search(query: str):
    logger.info(f"Searching: {query}")
    try:
        response = client.search(query=query, search_depth="advanced", max_results=5)
        return response["results"]
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return []