import os
from pathlib import Path
from dotenv import load_dotenv

# Load values from backend/.env when present.
load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BASE_DIR.parent

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./shopassist.db")
CHROMA_DIR = os.getenv("CHROMA_DIR", "./chroma_db")

POLICY_DIR = PROJECT_DIR / "data" / "policies"
