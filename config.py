from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_ROOT = BASE_DIR / "data" / "root"
CHROMA_DIR = BASE_DIR / "chroma_db"
TRASH_DIR = BASE_DIR / ".redudata_trash"

# Ollama-Konfiguration (muss im Team einheitlich per `ollama pull` geladen sein)
OLLAMA_HOST = "http://localhost:11434"
LLM_MODEL = "llama3.2"            # oder das Modell aus euren TI-Sessions
EMBEDDING_MODEL = "nomic-embed-text"

# Analyse- & RAG-Parameter
CHUNK_SIZE = 700
CHUNK_OVERLAP = 100
DUPLICATE_SIMILARITY_THRESHOLD = 0.95
SIMILAR_WARNING_THRESHOLD = 0.85
TOP_K_RESULTS = 8