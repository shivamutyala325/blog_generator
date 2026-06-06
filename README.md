# Blog Generator

An AI-powered blog generation platform built with LangGraph, Groq, and Tavily. A multi-agent pipeline researches the web, plans sections, writes content in parallel, and assembles a final blog post — streamed live to the UI.

---

## Architecture

```
┌─────────────────┐        HTTP/SSE        ┌──────────────────────┐
│  Streamlit UI   │ ─────────────────────► │   FastAPI Backend    │
│  (frontend)     │ ◄─────────────────────  │   (backend)          │
│  port 8501      │    streaming events     │   port 8000          │
└─────────────────┘                         └──────────┬───────────┘
                                                        │
                                            ┌───────────▼───────────┐
                                            │   LangGraph Pipeline  │
                                            │                       │
                                            │  Router → Research    │
                                            │       → Planner       │
                                            │       → Creator (x N) │
                                            │       → Merger        │
                                            └───────────┬───────────┘
                                                        │
                                         ┌──────────────┼──────────────┐
                                         │              │              │
                                   ┌─────▼────┐  ┌──────▼─────┐  ┌───▼──────┐
                                   │  Groq    │  │  Tavily    │  │ Postgres │
                                   │  LLM     │  │  Search    │  │    DB    │
                                   └──────────┘  └────────────┘  └──────────┘
```

### Agent Pipeline

| Agent | Role |
|-------|------|
| **Router** | Decides whether web research is needed for the topic |
| **Researcher** | Runs parallel Tavily web searches, collects evidence |
| **Planner** | Generates a structured blog outline (3–5 sections) |
| **Creator** | Writes each section in parallel (one agent per section) |
| **Merger** | Assembles all sections into the final blog post |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | [Groq](https://groq.com) — `meta-llama/llama-4-scout-17b-16e-instruct` |
| Agent framework | [LangGraph](https://langchain-ai.github.io/langgraph/) |
| Web search | [Tavily](https://tavily.com) |
| Backend API | [FastAPI](https://fastapi.tiangolo.com) + Uvicorn |
| Frontend | [Streamlit](https://streamlit.io) |
| Database | PostgreSQL 16 (via SQLAlchemy + psycopg2) |
| Containerisation | Docker + Docker Compose |

---

## Project Structure

```
blog_generator/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py          # FastAPI endpoints
│   │   ├── db/
│   │   │   ├── database.py        # SQLAlchemy engine + session
│   │   │   └── blog_model.py      # blogs table ORM model
│   │   ├── graph/
│   │   │   ├── builder.py         # LangGraph graph definition
│   │   │   └── nodes.py           # Node functions
│   │   ├── models/
│   │   │   ├── schemas.py         # Pydantic request/response models
│   │   │   └── state.py           # LangGraph state definition
│   │   ├── services/
│   │   │   ├── router.py          # Router agent logic
│   │   │   ├── searcher.py        # Tavily search logic
│   │   │   ├── planner.py         # Planner agent logic
│   │   │   ├── creator.py         # Creator agent logic
│   │   │   └── merger.py          # Section merger logic
│   │   ├── tools/
│   │   │   └── tavily_search.py   # Tavily client wrapper
│   │   └── utils/
│   │       └── logger.py          # Logging setup
│   ├── server.py                  # FastAPI app entry point
│   ├── requirements.txt           # Backend dependencies
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── streamlit_app.py           # Streamlit UI
│   ├── requirements.txt           # Frontend dependencies
│   ├── Dockerfile
│   └── .dockerignore
├── docker-compose.yml             # Local development (with build)
├── docker-compose.prod.yml        # Production (pulls from Docker Hub)
├── .env                           # API keys (never committed)
└── .gitignore
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/stream-blog` | Stream blog generation as SSE events |
| `POST` | `/api/generate-blog` | Generate a blog (blocking) |
| `GET` | `/api/blogs` | List all generated blogs |
| `GET` | `/api/blogs/{id}` | Get a blog by ID |
| `GET` | `/api/health` | Health check |
| `GET` | `/docs` | Interactive API docs (Swagger UI) |

---

## Local Development

### Prerequisites

- Python 3.12
- Docker (for Postgres)
- A [Groq API key](https://console.groq.com)
- A [Tavily API key](https://app.tavily.com)

### 1. Clone the repository

```bash
git clone https://github.com/youruser/blog_generator.git
cd blog_generator
```

### 2. Create the `.env` file

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
MODEL=meta-llama/llama-4-scout-17b-16e-instruct
```

### 3. Start Postgres

```bash
docker compose up db -d
```

### 4. Set up the backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn server:app --reload
```

Backend runs at `http://localhost:8000`

### 5. Start the frontend

Open a new terminal:

```bash
cd frontend
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Frontend runs at `http://localhost:8501`

---

## Docker Deployment (Full Stack)

Build and run all three services (backend, frontend, Postgres) with a single command:

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| Streamlit UI | http://localhost:8501 |
| FastAPI | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

Stop all services:

```bash
docker compose down
```

Stop and remove the database volume (deletes all blogs):

```bash
docker compose down -v
```

---

## Production Deployment on AWS EC2

### 1. Push images to Docker Hub

```bash
docker login

docker tag blog_generator-backend:latest youruser/blog_generator-backend:latest
docker tag blog_generator-frontend:latest youruser/blog_generator-frontend:latest

docker push youruser/blog_generator-backend:latest
docker push youruser/blog_generator-frontend:latest
```

### 2. Launch an EC2 instance

- AMI: Ubuntu 22.04 LTS
- Type: t2.small or larger
- Security group — open inbound ports:

| Port | Purpose |
|------|---------|
| 22 | SSH |
| 8000 | FastAPI backend |
| 8501 | Streamlit frontend |

### 3. Install Docker on EC2

```bash
ssh -i your-key.pem ubuntu@<ec2-public-ip>

sudo apt update && sudo apt install -y docker.io docker-compose-plugin
sudo usermod -aG docker ubuntu
newgrp docker
```

### 4. Copy files to EC2

```bash
scp -i your-key.pem docker-compose.prod.yml ubuntu@<ec2-ip>:~/docker-compose.yml
scp -i your-key.pem .env ubuntu@<ec2-ip>:~/.env
```

### 5. Run on EC2

```bash
docker compose pull
docker compose up -d
```

Access the app at:
- `http://<ec2-public-ip>:8501` — Streamlit UI
- `http://<ec2-public-ip>:8000/docs` — API docs

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | Groq API key for LLM inference |
| `TAVILY_API_KEY` | Tavily API key for web search |
| `MODEL` | Groq model ID to use |
| `DATABASE_URL` | PostgreSQL connection string (set automatically in Docker) |
| `API_BASE_URL` | Backend URL used by the frontend (set automatically in Docker) |

---

## Database Schema

```sql
CREATE TABLE blogs (
    id          SERIAL PRIMARY KEY,
    topic       VARCHAR(500) NOT NULL,
    description TEXT,
    content     TEXT NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
```

Tables are created automatically on backend startup via SQLAlchemy's `create_all`.

---

## License

MIT
