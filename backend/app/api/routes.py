from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
import json
from app.graph.builder import build_graph
from app.db.database import get_db, SessionLocal
from app.db.blog_model import Blog
from app.utils.logger import get_logger

logger = get_logger("routes")

router = APIRouter(prefix="/api", tags=["blog"])


# ── Request / Response schemas ────────────────────────────────────────────────

class BlogRequest(BaseModel):
    topic: str
    description: Optional[str] = None


class BlogResponse(BaseModel):
    status: str
    topic: str
    blog_id: int
    final: Optional[str] = None
    sections: Optional[int] = None


class BlogListItem(BaseModel):
    id: int
    topic: str
    created_at: datetime

    model_config = {"from_attributes": True}


class BlogDetail(BaseModel):
    id: int
    topic: str
    description: Optional[str]
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _node_detail(node: str, update: dict) -> str:
    if node == "router":
        needs = update.get("needs_research", False)
        queries = update.get("queries", [])
        return f"needs_research: {needs}" + (f", {len(queries)} queries" if queries else "")
    if node == "research":
        return f"{len(update.get('evidence', []))} results found"
    if node == "planner":
        plan = update.get("plan")
        if plan:
            count = len(plan.tasks) if hasattr(plan, "tasks") else 0
            return f"{count} sections planned"
        return ""
    if node == "creator":
        return f"section written ({len(update.get('sections', []))} so far)"
    if node == "merger":
        return "blog assembled"
    return ""


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/generate-blog", response_model=BlogResponse)
async def generate_blog(request: BlogRequest, db: Session = Depends(get_db)):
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
            "final": "",
        }
        result = graph.invoke(state)
        content = result.get("final", "")

        blog = Blog(topic=request.topic, description=request.description, content=content)
        db.add(blog)
        db.commit()
        db.refresh(blog)

        logger.info(f"Blog saved to DB with id={blog.id}")
        return BlogResponse(
            status="success",
            topic=request.topic,
            blog_id=blog.id,
            final=content,
            sections=len(result.get("sections", [])),
        )
    except Exception as e:
        logger.error(f"Error generating blog: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream-blog")
async def stream_blog(request: BlogRequest):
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

            for chunk in graph.stream(state, stream_mode="updates"):
                for node, update in chunk.items():
                    detail = _node_detail(node, update)
                    yield f"data: {json.dumps({'node': node, 'status': 'done', 'detail': detail})}\n\n"
                    if node == "merger":
                        final_content = update.get("final", "")

            # Save to DB with a dedicated session (generator runs in a thread)
            with SessionLocal() as session:
                blog = Blog(
                    topic=request.topic,
                    description=request.description,
                    content=final_content,
                )
                session.add(blog)
                session.commit()
                session.refresh(blog)
                blog_id = blog.id

            logger.info(f"Streamed blog saved to DB with id={blog_id}")
            yield f"data: {json.dumps({'node': '__done__', 'status': 'done', 'final': final_content, 'blog_id': blog_id})}\n\n"

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'node': '__error__', 'status': 'error', 'detail': str(e)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/blogs", response_model=list[BlogListItem])
async def list_blogs(db: Session = Depends(get_db)):
    blogs = db.query(Blog).order_by(Blog.created_at.desc()).all()
    return blogs


@router.get("/blogs/{blog_id}", response_model=BlogDetail)
async def get_blog(blog_id: int, db: Session = Depends(get_db)):
    blog = db.get(Blog, blog_id)
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    return blog


@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "blog-agent"}


@router.get("/info")
async def info():
    return {
        "service": "Blog Agent API",
        "version": "1.0.0",
        "description": "AI-powered blog generation service using LangGraph and Groq",
        "endpoints": [
            "POST /api/generate-blog",
            "POST /api/stream-blog",
            "GET  /api/blogs",
            "GET  /api/blogs/{id}",
            "GET  /api/health",
            "GET  /api/info",
        ],
    }
