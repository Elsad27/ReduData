import logging 
import requests
import chromadb
from chromadb.api import ClientAPI
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma

import config

logger = logging.getLogger(__name__)

def check_services() -> dict[str, bool]:
    """Prüft, ob Ollama und ChromaDB erreichbar sind."""
    status = {"ollama": False, "chroma": False}
    try:
        r = requests.get(f"{config.OLLAMA_HOST}/api/tags", timeout=3)
        status["ollama"] = r.status_code == 200
    except requests.RequestException:
        pass

    try:
        r = requests.get(f"http://{config.CHROMA_HOST}:{config.CHROMA_PORT}/api/v2/heartbeat", timeout=3)
        status["chroma"] = r.status_code == 200
    except requests.RequestException:
        pass

    return status


def ensure_models_available() -> None:
    """Stellt sicher, dass LLM und Embedding-Modell in Ollama geladen sind."""
    r = requests.get(f"{config.OLLAMA_HOST}/api/tags", timeout=5)
    r.raise_for_status()
    installed = {m["name"] for m in r.json().get("models", [])}

    for model_name in [config.LLM_MODEL, config.EMBEDDING_MODEL]:
        if not any(name.startswith(model_name.lower()) or name.lower().startswith(model_name.lower()) for name in installed):
            logger.info(f"Lade fehlendes Ollama-Modell herunter: {model_name}")
            pull_resp = requests.post(
                f"{config.OLLAMA_HOST}/api/pull",
                json={"name": model_name, "stream": False},
                timeout=600,
            )
            pull_resp.raise_for_status()


def get_llm() -> ChatOllama:
    return ChatOllama(
        model=config.LLM_MODEL,
        base_url=config.OLLAMA_HOST,
        num_ctx=4096,
        num_predict=400,
        temperature=0.1,  # niedrig für faktengetreue Berichte ohne Halluzinationen
    )


def get_embedding_model() -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=config.EMBEDDING_MODEL,
        base_url=config.OLLAMA_HOST,
    )


def get_chroma_client() -> ClientAPI:
    return chromadb.HttpClient(host=config.CHROMA_HOST, port=config.CHROMA_PORT)


def get_vector_store(collection_name: str = config.CHROMA_COLLECTION) -> Chroma:
    return Chroma(
        client=get_chroma_client(),
        collection_name=collection_name,
        embedding_function=get_embedding_model(),
    )