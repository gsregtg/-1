import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'default-secret-key-change-me')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-me')
    # Allow JWT to be sent in headers (default) and ensure CSRF is handled correctly if cookies were used
    # But here we use headers, so CSRF is not typically needed unless enforcing it.
    # Disabling CSRF protection for now to rule it out, as we are using Bearer tokens.
    JWT_COOKIE_CSRF_PROTECT = False
    
    # SQLite
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Neo4j Config
    NEO4J_URI = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER = os.getenv('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', 'password')
    
    # LLM Config (DashScope / Qwen)
    DASHSCOPE_API_KEY = os.getenv('DASHSCOPE_API_KEY')
    
    # Uploads
    # UPLOAD_FOLDER is in backend/uploads, so we go up one level from app/config.py
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024 # 16MB limit
