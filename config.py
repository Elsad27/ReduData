import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_ROOT = BASE_DIR / "data" / "root"
TRASH_DIR = BASE_DIR / ".redudata_trash"

# Ollama & ChromaDB (laufen über eure docker-compose.yml)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
CHROMA_COLLECTION = "redudata_docs"

LLM_MODEL = "llama3.2:1b"
EMBEDDING_MODEL = "bge-m3"

# Analyse- & RAG-Parameter
CHUNK_SIZE = 700
CHUNK_OVERLAP = 100
DUPLICATE_SIMILARITY_THRESHOLD = 0.95
SIMILAR_WARNING_THRESHOLD = 0.85
TOP_K_RESULTS = 6