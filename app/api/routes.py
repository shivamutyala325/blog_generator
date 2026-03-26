from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os
from app.graph.builder import build_graph
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["blog"])

class BlogRequest(BaseModel):
    topic: str
    description: Optional[str] = None

class BlogResponse(BaseModel):
    status: str
    topic: str
    final: Optional[str] = None
    sections: Optional[int] = None
    saved_path: Optional[str] = None

@router.post("/generate-blog", response_model=BlogResponse)
async def generate_blog(request: BlogRequest):
    """Generate a blog post from a given topic."""
    try:
        logger.info(f"Generating blog for topic: {request.topic}")
        
        graph = build_graph()
        
        state = {
            "topic": request.topic,
            "sections": [],
            "needs_research": False,
            "queries": [],
            "evidence": [],
            "plan": None,
            "final": ""
        }
        
        result = graph.invoke(state)
        
        # Save the generated blog to blogs folder
        blogs_dir = "blogs"
        os.makedirs(blogs_dir, exist_ok=True)
        safe_topic = request.topic.replace(" ", "_").replace("/", "_").replace("\\", "_").lower()
        filename = f"{safe_topic}.md"
        filepath = os.path.join(blogs_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(result.get("final", ""))
        
        logger.info(f"Blog saved to: {filepath}")
        logger.info(f"Blog generation completed for topic: {request.topic}")
        
        return BlogResponse(
            status="success",
            topic=request.topic,
            final=result.get("final"),
            sections=len(result.get("sections", [])),
            saved_path=filepath
        )
    except Exception as e:
        logger.error(f"Error generating blog: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating blog: {str(e)}")

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "blog-agent"}

@router.get("/info")
async def info():
    """Service information endpoint."""
    return {
        "service": "Blog Agent API",
        "version": "1.0.0",
        "description": "AI-powered blog generation service using LangGraph and Ollama with multipule agents",
        "endpoints": [
            "POST /api/generate-blog - Generate a blog post",
            "GET /api/health - Health check",
            "GET /api/info - Service information"
        ]
    }
