import streamlit as st
import httpx
import json
import os

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000/api")

NODES_ORDER = ["router", "research", "planner", "creator", "merger"]
NODE_LABELS = {
    "router": "Router — decide if research needed",
    "research": "Research — web search",
    "planner": "Planner — outline sections",
    "creator": "Creator — write sections",
    "merger": "Merger — assemble final blog",
}

st.set_page_config(
    page_title="Blog Generator",
    page_icon="✍️",
    layout="wide",
)


def load_blog_history() -> list[dict]:
    try:
        r = httpx.get(f"{API_BASE}/blogs", timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return []


def fetch_blog(blog_id: int) -> dict | None:
    try:
        r = httpx.get(f"{API_BASE}/blogs/{blog_id}", timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def check_backend() -> bool:
    try:
        r = httpx.get(f"{API_BASE}/health", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


# ── Session state defaults ────────────────────────────────────────────────────
if "generated_blog" not in st.session_state:
    st.session_state.generated_blog = None
if "generated_topic" not in st.session_state:
    st.session_state.generated_topic = ""
if "viewed_blog" not in st.session_state:
    st.session_state.viewed_blog = None
if "viewed_topic" not in st.session_state:
    st.session_state.viewed_topic = ""

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("✍️ Blog Generator")
    st.divider()

    if st.button("＋ New Blog", use_container_width=True, type="primary"):
        st.session_state.generated_blog = None
        st.session_state.generated_topic = ""
        st.session_state.viewed_blog = None
        st.session_state.viewed_topic = ""
        st.rerun()

    st.subheader("Past Blogs")
    history = load_blog_history()
    if not history:
        st.caption("No blogs generated yet.")
    else:
        for item in history:
            label = item["topic"].title()
            if st.button(label, key=f"hist_{item['id']}", use_container_width=True):
                blog = fetch_blog(item["id"])
                if blog:
                    st.session_state.viewed_blog = blog["content"]
                    st.session_state.viewed_topic = blog["topic"]
                    st.session_state.generated_blog = None
                st.rerun()

# ── Main area ─────────────────────────────────────────────────────────────────
st.title("Blog Generator")
st.caption("Powered by LangGraph · Groq · Tavily")

# Viewing a past blog
if st.session_state.viewed_blog:
    st.subheader(st.session_state.viewed_topic.title())
    st.markdown(st.session_state.viewed_blog)
    safe_name = st.session_state.viewed_topic.replace(" ", "_").replace("/", "_").lower() + ".md"
    st.download_button(
        label="Download .md",
        data=st.session_state.viewed_blog,
        file_name=safe_name,
        mime="text/markdown",
    )
    st.stop()

# Showing a freshly generated blog
if st.session_state.generated_blog:
    st.subheader(st.session_state.generated_topic.title())
    st.markdown(st.session_state.generated_blog)
    safe_name = st.session_state.generated_topic.replace(" ", "_").replace("/", "_").lower() + ".md"
    st.download_button(
        label="Download .md",
        data=st.session_state.generated_blog,
        file_name=safe_name,
        mime="text/markdown",
    )
    st.stop()

# Generation form
if not check_backend():
    st.error(
        "FastAPI backend is not reachable at the configured API URL. "
        "Start it with: `python server.py`"
    )
    st.stop()

with st.form("generate_form"):
    topic = st.text_input(
        "Topic *",
        placeholder="e.g. The future of edge computing in enterprise networks",
    )
    description = st.text_area(
        "Description (optional)",
        placeholder="Any specific angle, audience, or focus you want...",
        height=80,
    )
    submitted = st.form_submit_button("Generate Blog", type="primary", use_container_width=True)

if not submitted:
    st.stop()

if not topic.strip():
    st.warning("Please enter a topic.")
    st.stop()

# ── Streaming generation ──────────────────────────────────────────────────────
st.divider()
st.subheader("Generating your blog...")

node_states: dict[str, dict] = {n: {"status": "pending", "detail": ""} for n in NODES_ORDER}
progress_slots = {}

progress_container = st.container()
with progress_container:
    for node in NODES_ORDER:
        progress_slots[node] = st.empty()


def render_progress():
    for node in NODES_ORDER:
        s = node_states[node]
        label = NODE_LABELS[node]
        if s["status"] == "done":
            detail = f" — {s['detail']}" if s["detail"] else ""
            progress_slots[node].success(f"**{label}**{detail}")
        elif s["status"] == "running":
            progress_slots[node].info(f"**{label}** ⏳")
        else:
            progress_slots[node].caption(f"{label}")


render_progress()

final_blog = ""
error_msg = ""

try:
    payload = {"topic": topic.strip()}
    if description.strip():
        payload["description"] = description.strip()

    node_states["router"]["status"] = "running"
    render_progress()

    with httpx.stream("POST", f"{API_BASE}/stream-blog", json=payload, timeout=300) as response:
        if response.status_code != 200:
            error_msg = f"Backend error: HTTP {response.status_code}"
        else:
            pending_iter = iter(NODES_ORDER)
            current_pending = next(pending_iter, None)

            for line in response.iter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line[len("data:"):].strip()
                if not raw:
                    continue

                event = json.loads(raw)
                node = event.get("node")

                if node == "__done__":
                    final_blog = event.get("final", "")
                    break

                if node == "__error__":
                    error_msg = event.get("detail", "Unknown error")
                    break

                if node in node_states:
                    node_states[node]["status"] = "done"
                    node_states[node]["detail"] = event.get("detail", "")

                    while current_pending and current_pending != node:
                        current_pending = next(pending_iter, None)
                    current_pending = next(pending_iter, None)
                    if current_pending:
                        node_states[current_pending]["status"] = "running"

                    render_progress()

except httpx.ReadTimeout:
    error_msg = "Request timed out. Blog generation is taking too long."
except Exception as e:
    error_msg = str(e)

if error_msg:
    st.error(f"Generation failed: {error_msg}")
    st.stop()

for node in NODES_ORDER:
    if node_states[node]["status"] != "done":
        node_states[node]["status"] = "done"
render_progress()

st.divider()
st.session_state.generated_blog = final_blog
st.session_state.generated_topic = topic.strip()
st.rerun()
