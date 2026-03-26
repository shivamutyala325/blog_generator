import os
from dotenv import load_dotenv

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_APIKEY")
MODEL_NAME = "mistral"