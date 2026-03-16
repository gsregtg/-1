# Computer Textbook Knowledge Graph QA System

## Project Structure
- `backend/`: Flask application (API, Neo4j, SQLite, LLM)
- `frontend/`: Vue 3 application (UI, Charts, Chat)

## Prerequisites
- Python 3.8+
- Node.js 16+
- Neo4j Database (Running locally on port 7687)
- Aliyun DashScope API Key (for Qwen LLM)

## Setup & Run

### 1. Backend
```bash
cd backend
pip install -r requirements.txt

# Create .env file with your secrets
# See config.py for required variables:
# SECRET_KEY, NEO4J_URI, NEO4J_PASSWORD, DASHSCOPE_API_KEY
```

Run the backend:
```bash
python run.py
```
The server will start at `http://localhost:5000`.
Default Admin User: `admin` / `admin123` (Created on first run)

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Access the frontend at `http://localhost:5173`.

## Features
- **Admin Portal**: Manage documents, Knowledge Graph, Visualization, Users.
- **User Portal**: Smart Chat Interface.
- **RAG**: Combines Neo4j graph data with Qwen-Flash LLM for answers.
