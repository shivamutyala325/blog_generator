from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import os
import json
from app.graph.builder import build_graph
from app.utils.logger import get_logger

logger = get_logger("routes")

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

@router.post("/stream-blog")
async def stream_blog(request: BlogRequest):
    """Stream blog generation progress as server-sent events."""

    def _node_detail(node: str, update: dict) -> str:
        if node == "router":
            needs = update.get("needs_research", False)
            queries = update.get("queries", [])
            return f"needs_research: {needs}" + (f", {len(queries)} queries" if queries else "")
        if node == "research":
            evidence = update.get("evidence", [])
            return f"{len(evidence)} results found"
        if node == "planner":
            plan = update.get("plan")
            if plan:
                count = len(plan.tasks) if hasattr(plan, "tasks") else 0
                return f"{count} sections planned"
            return ""
        if node == "creator":
            sections = update.get("sections", [])
            return f"section written ({len(sections)} so far)"
        if node == "merger":
            return "blog assembled"
        return ""

    def event_stream():
        try:
            graph = build_graph()
            state = {
                "topic": request.topic,
                "sections": [],
                "needs_research": False,
                "queries": [],
                "evidence": [],
                "plan": None,
                "final": "",
            }

            final_content = ""
            saved_path = ""

            for chunk in graph.stream(state, stream_mode="updates"):
                for node, update in chunk.items():
                    detail = _node_detail(node, update)
                    payload = {"node": node, "status": "done", "detail": detail}
                    yield f"data: {json.dumps(payload)}\n\n"

                    if node == "merger":
                        final_content = update.get("final", "")

            # Save blog
            blogs_dir = "blogs"
            os.makedirs(blogs_dir, exist_ok=True)
            safe_topic = request.topic.replace(" ", "_").replace("/", "_").replace("\\", "_").lower()
            filename = f"{safe_topic}.md"
            saved_path = os.path.join(blogs_dir, filename)
            with open(saved_path, "w", encoding="utf-8") as f:
                f.write(final_content)

            done_payload = {
                "node": "__done__",
                "status": "done",
                "final": final_content,
                "saved_path": saved_path,
            }
            yield f"data: {json.dumps(done_payload)}\n\n"

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            err_payload = {"node": "__error__", "status": "error", "detail": str(e)}
            yield f"data: {json.dumps(err_payload)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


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
